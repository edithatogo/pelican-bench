"""Exercise offline, source-bound bootstrap proposals and partial-update refusal."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract
ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "refresh_uv_bootstrap", ROOT / "scripts/refresh_uv_bootstrap.py"
)
assert SPEC is not None and SPEC.loader is not None
refresh = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(refresh)


def encoded(value):
    return (json.dumps(value, sort_keys=True) + "\n").encode()


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def metadata(version="0.13.15"):
    wheels = []
    for suffix, character in [("manylinux_2_17_x86_64", "a"), ("macosx_11_0_arm64", "b")]:
        name = f"uv-{version}-py3-none-{suffix}.whl"
        wheels.append(
            {
                "filename": name,
                "packagetype": "bdist_wheel",
                "url": "https://files.pythonhosted.org/packages/ab/cd/" + name,
                "digests": {"sha256": character * 64},
                "size": 20,
                "yanked": False,
            }
        )
    pypi = {"info": {"name": "uv", "version": version, "requires_dist": None}, "urls": wheels}
    config = {
        "architecture": "amd64",
        "os": "linux",
        "config": {
            "Labels": {
                "org.opencontainers.image.version": version,
                "org.opencontainers.image.source": "https://github.com/astral-sh/uv",
            }
        },
    }
    config_bytes = encoded(config)
    manifest = {
        "schemaVersion": 2,
        "mediaType": "application/vnd.oci.image.manifest.v1+json",
        "config": {
            "mediaType": "application/vnd.oci.image.config.v1+json",
            "digest": digest(config_bytes),
            "size": len(config_bytes),
        },
        "layers": [
            {
                "mediaType": "application/vnd.oci.image.layer.v1.tar+gzip",
                "digest": "sha256:" + "c" * 64,
                "size": 42,
            }
        ],
    }
    return pypi, manifest, config


def make_lock(values=None, version="0.13.15"):
    pypi, manifest, config = values or metadata(version)
    return refresh.build_lock(
        encoded(pypi),
        encoded(manifest),
        encoded(config),
        version,
        "2026-12-16",
        digest(encoded(manifest)),
    )


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    lock = make_lock()
    files = {
        refresh.REQUIREMENTS: refresh.render_requirements(lock),
        refresh.LOCK: json.dumps(lock, indent=2, sort_keys=True) + "\n",
        refresh.BUILDER: '"""Fixture deployment preparer."""\nUV_VERSION = "0.13.15"\n',
        refresh.PINS: json.dumps(
            {"schema_version": "openenv-container-pins-v1", "images": [lock["resolver"]]},
            indent=2,
        )
        + "\n",
    }
    for name in refresh.DOCKERFILES:
        files[name] = refresh.resolver_from(lock) + "\nFROM python@sha256:" + "d" * 64 + "\n"
    frozen = ".github/workflows/local-cpu-canary.yml"
    files[frozen] = "# frozen test input\n"
    files[refresh.STUDY_LOCK] = json.dumps(
        {"files": [{"path": frozen, "sha256": digest(files[frozen].encode())}]}
    )
    for name in refresh.PROJECT_LOCKS:
        files[name] = "# unchanged project closure\n"
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return root


def snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_candidate_is_complete_deterministic_and_does_not_write_the_repository(project, tmp_path):
    before = snapshot(project)
    lock = make_lock(version="0.13.16")
    report, patch = refresh.prepare_proposal(project, lock)
    assert (report, patch) == refresh.prepare_proposal(project, lock)
    assert snapshot(project) == before
    assert report["network_observation_performed"] is False
    assert report["candidate_executed"] is False
    assert report["review_status"] == "required"
    assert set(report["changes"]) == set(refresh.MANAGED_PATHS)
    output = tmp_path / "candidate"
    refresh.write_proposal(output, project, report, patch)
    result = subprocess.run(
        ["git", "apply", "--check", str(output / "update.patch")],
        cwd=project,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    subprocess.run(["git", "apply", str(output / "update.patch")], cwd=project, check=True)
    assert refresh.validate_current(project)["version"] == "0.13.16"
    for name in [
        *refresh.PROJECT_LOCKS,
        refresh.STUDY_LOCK,
        ".github/workflows/local-cpu-canary.yml",
    ]:
        assert (project / name).read_bytes() == before[name]


def test_current_version_is_a_noop_and_legacy_source_gets_a_new_lock(project):
    lock = make_lock()
    report, patch = refresh.prepare_proposal(project, lock)
    assert report["changes"] == {}
    assert patch == ""
    (project / refresh.LOCK).unlink()
    report, patch = refresh.prepare_proposal(project, lock)
    assert set(report["changes"]) == {refresh.LOCK}
    assert "--- /dev/null" in patch


@pytest.mark.parametrize("target", refresh.MANAGED_PATHS)
def test_each_partial_version_update_is_rejected(project, target):
    path = project / target
    text = path.read_text()
    assert "0.13.15" in text
    path.write_text(text.replace("0.13.15", "0.13.16"))
    with pytest.raises(refresh.BootstrapError):
        refresh.validate_current(project)


def test_candidate_can_reconcile_a_valid_partial_bot_bump(project):
    requirement = project / refresh.REQUIREMENTS
    requirement.write_text(requirement.read_text().replace("0.13.15", "0.13.16"))
    with pytest.raises(refresh.BootstrapError):
        refresh.validate_current(project)
    report, patch = refresh.prepare_proposal(project, make_lock(version="0.13.16"))
    assert refresh.BUILDER in report["changes"]
    assert 'UV_VERSION = "0.13.16"' in patch


@pytest.mark.parametrize(
    "case",
    [
        "wrong-name",
        "wrong-version",
        "yanked",
        "duplicate",
        "wrong-wheel-version",
        "wrong-host",
        "credentials",
        "filename-disagreement",
        "missing-hash",
        "dependency",
        "missing-dependency-field",
        "boolean-size",
        "source-only",
        "extra-option",
    ],
)
def test_unreviewable_pypi_metadata_is_rejected(case):
    pypi, manifest, config = metadata()
    wheel = pypi["urls"][0]
    if case == "wrong-name":
        pypi["info"]["name"] = "another-project"
    elif case == "wrong-version":
        pypi["info"]["version"] = "0.13.14"
    elif case == "yanked":
        wheel["yanked"] = True
    elif case == "duplicate":
        pypi["urls"].append(copy.deepcopy(wheel))
    elif case == "wrong-wheel-version":
        wheel["filename"] = wheel["filename"].replace("0.13.15", "0.13.14")
    elif case == "wrong-host":
        wheel["url"] = wheel["url"].replace("files.pythonhosted.org", "untrusted.example")
    elif case == "credentials":
        wheel["url"] = wheel["url"].replace("https://", "https://user:password@")
    elif case == "filename-disagreement":
        wheel["url"] += ".other"
    elif case == "missing-hash":
        wheel["digests"] = {}
    elif case == "dependency":
        pypi["info"]["requires_dist"] = ["another-project"]
    elif case == "missing-dependency-field":
        del pypi["info"]["requires_dist"]
    elif case == "boolean-size":
        wheel["size"] = True
    elif case == "source-only":
        for item in pypi["urls"]:
            item["packagetype"] = "sdist"
    else:
        wheel["filename"] += "\n--extra-index-url https://untrusted.example"
    with pytest.raises(refresh.BootstrapError):
        make_lock((pypi, manifest, config))


@pytest.mark.parametrize("requires_dist", [None, []])
def test_explicit_empty_dependency_observations_are_accepted(requires_dist):
    pypi, manifest, config = metadata()
    pypi["info"]["requires_dist"] = requires_dist
    assert make_lock((pypi, manifest, config))["version"] == "0.13.15"


@pytest.mark.parametrize(
    "case",
    [
        "manifest-digest",
        "config-digest",
        "config-size",
        "platform",
        "version-label",
        "source-label",
        "index",
        "media-type",
        "duplicate-layer",
        "empty-layers",
        "boolean-size",
    ],
)
def test_oci_bytes_descriptors_and_platform_are_verified(case):
    pypi, manifest, config = metadata()
    expected = digest(encoded(manifest))
    if case == "manifest-digest":
        expected = "sha256:" + "0" * 64
    elif case == "config-digest":
        manifest["config"]["digest"] = "sha256:" + "0" * 64
    elif case == "config-size":
        manifest["config"]["size"] += 1
    elif case == "platform":
        config["architecture"] = "arm64"
        manifest["config"]["digest"] = digest(encoded(config))
        manifest["config"]["size"] = len(encoded(config))
    elif case in {"version-label", "source-label"}:
        label = "org.opencontainers.image." + case.removesuffix("-label")
        config["config"]["Labels"][label] = "unrelated"
        manifest["config"]["digest"] = digest(encoded(config))
        manifest["config"]["size"] = len(encoded(config))
    elif case == "index":
        manifest["mediaType"] = "application/vnd.oci.image.index.v1+json"
    elif case == "media-type":
        manifest["config"]["mediaType"] = "application/octet-stream"
    elif case == "duplicate-layer":
        manifest["layers"].append(copy.deepcopy(manifest["layers"][0]))
    elif case == "empty-layers":
        manifest["layers"] = []
    else:
        manifest["layers"][0]["size"] = True
    if case != "manifest-digest":
        expected = digest(encoded(manifest))
    with pytest.raises(refresh.BootstrapError):
        refresh.build_lock(
            encoded(pypi), encoded(manifest), encoded(config), "0.13.15", "2026-12-16", expected
        )


@pytest.mark.parametrize("data", [b'{"info":1,"info":2}', b'{"x":NaN}', b"[", b"\xff"])
def test_invalid_or_duplicate_json_never_becomes_metadata(data):
    _, manifest, config = metadata()
    with pytest.raises(refresh.BootstrapError):
        refresh.build_lock(
            data,
            encoded(manifest),
            encoded(config),
            "0.13.15",
            "2026-12-16",
            digest(encoded(manifest)),
        )


@pytest.mark.parametrize("case", ["symlink", "symlink-parent", "directory", "oversized"])
def test_inputs_are_bounded_regular_files_without_symlinks(tmp_path, case):
    actual = tmp_path / "actual.json"
    actual.write_text("{}")
    candidate = tmp_path / "candidate.json"
    if case == "symlink":
        candidate.symlink_to(actual)
    elif case == "symlink-parent":
        linked = tmp_path / "linked"
        linked.symlink_to(tmp_path, target_is_directory=True)
        candidate = linked / actual.name
    elif case == "directory":
        candidate.mkdir()
    else:
        candidate.write_bytes(b" " * (refresh.MAX_METADATA_BYTES + 1))
    with pytest.raises(refresh.BootstrapError):
        refresh.read_bytes(candidate)


def test_a_modified_frozen_input_blocks_proposal_without_creating_output(project):
    (project / ".github/workflows/local-cpu-canary.yml").write_text("changed\n")
    with pytest.raises(refresh.BootstrapError, match="frozen"):
        refresh.prepare_proposal(project, make_lock(version="0.13.16"))


def test_unexpected_requirement_or_unrelated_version_is_not_silently_repaired(project):
    requirement = project / refresh.REQUIREMENTS
    original = requirement.read_text()
    for changed in [original + "another-project==1.0\n", original.replace("0.13.15", "0.99.0")]:
        requirement.write_text(changed)
        with pytest.raises(refresh.BootstrapError):
            refresh.prepare_proposal(project, make_lock(version="0.13.16"))


@pytest.mark.parametrize("case", ["inside-repository", "already-exists", "symlink-parent"])
def test_output_cannot_replace_inputs_or_mutate_the_repository(project, tmp_path, case):
    output = project / "new-output" if case == "inside-repository" else tmp_path / "output"
    if case == "already-exists":
        output.mkdir()
    elif case == "symlink-parent":
        linked = tmp_path / "linked-output"
        linked.symlink_to(tmp_path, target_is_directory=True)
        output = linked / "new-output"
    before = snapshot(project)
    with pytest.raises(refresh.BootstrapError):
        refresh.write_proposal(output, project, {}, "")
    assert snapshot(project) == before


def test_cli_check_has_no_side_effects_and_failures_have_no_success_receipt(project, tmp_path):
    before = snapshot(project)
    assert refresh.main(["--root", str(project), "--check"]) == 0
    assert snapshot(project) == before
    assert (
        refresh.main(
            [
                "--root",
                str(project),
                "--version",
                "0.11.8",
                "--observed-date",
                "2026-12-16",
                "--pypi-json",
                str(tmp_path / "missing.json"),
                "--manifest-json",
                str(tmp_path / "missing.json"),
                "--config-json",
                str(tmp_path / "missing.json"),
                "--manifest-digest",
                "sha256:" + "0" * 64,
                "--output",
                str(tmp_path / "failed-output"),
            ]
        )
        == 1
    )
    assert not (tmp_path / "failed-output").exists()
