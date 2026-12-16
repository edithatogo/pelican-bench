from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import textwrap
import zipfile
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "release_inputs", ROOT / "scripts/check_release_inputs.py"
)
assert SPEC is not None and SPEC.loader is not None
inputs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(inputs)

IDENTITY = {
    "repository": "edithatogo/pelican-bench",
    "commit": "a" * 40,
    "tag": "v0.4.0-alpha.1",
    "run_id": "123",
    "run_attempt": "1",
}


def _git(root: Path, *arguments: str) -> str:
    assert root.resolve() != ROOT.resolve(), (
        "release fixture must never change the project Git state"
    )
    completed = subprocess.run(
        [
            "git",
            "-c",
            "user.name=Release fixture",
            "-c",
            "user.email=fixture@example.invalid",
            *arguments,
        ],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
        timeout=15,
    )
    return completed.stdout.strip()


def _commit(root: Path) -> None:
    _git(root, "add", ".")
    _git(root, "commit", "--quiet", "--allow-empty", "-m", "release fixture")
    _git(root, "tag", "--force", IDENTITY["tag"])


def _distributions(directory: Path, version: str = "0.4.0a1") -> None:
    metadata = f"Metadata-Version: 2.4\nName: pelicanbench\nVersion: {version}\n\n".encode()
    with zipfile.ZipFile(directory / "package.whl", "w") as wheel:
        wheel.writestr(f"pelicanbench-{version}.dist-info/METADATA", metadata)
    with tarfile.open(directory / "package.tar.gz", "w:gz") as sdist:
        info = tarfile.TarInfo(f"pelicanbench-{version}/PKG-INFO")
        info.size = len(metadata)
        sdist.addfile(info, io.BytesIO(metadata))


def _checksums(directory: Path) -> None:
    complete = directory / "complete-release"
    for base, target, recursive in (
        (complete, complete / "SHA256SUMS", True),
        (directory, directory / "PYTHON_DISTRIBUTION_SHA256SUMS", False),
    ):
        paths = base.rglob("*") if recursive else base.iterdir()
        rows = [
            f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(base).as_posix()}\n"
            for path in sorted(paths)
            if path.is_file() and path != target
        ]
        target.write_text("".join(rows))


@pytest.fixture
def release_tree(tmp_path: Path) -> tuple[Path, Path]:
    root, directory = tmp_path / "source", tmp_path / "dist"
    for relative in inputs.SOURCE_FILES:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# trusted source\n")
    for relative in inputs.METADATA_FILES:
        (root / relative).write_bytes((ROOT / relative).read_bytes())
    (root / ".gitignore").write_text("dist/\nartifacts/\n")
    _git(root, "init", "--quiet")
    _commit(root)
    (directory / "complete-release/evidence").mkdir(parents=True)
    _distributions(directory)
    for name, document in inputs.generated_metadata(root, IDENTITY["tag"]).items():
        (directory / name).write_text(json.dumps(document))
    (directory / "complete-release/evidence/receipt.json").write_text('{"passed": true}\n')
    _checksums(directory)
    return root, directory


@pytest.mark.parametrize(
    ("package", "citation"),
    [
        ("1.0.0", "1.0.0"),
        ("0.4.0a1", "0.4.0-alpha.1"),
        ("1.0.0b2", "1.0.0-beta.2"),
        ("1.0.0rc3", "1.0.0-rc.3"),
    ],
)
def test_release_version_spellings_are_equivalent(package: str, citation: str) -> None:
    assert inputs.canonical_version(package) == inputs.canonical_version(citation)


@pytest.mark.parametrize("relative", inputs.METADATA_FILES)
def test_any_version_drift_blocks_the_release(release_tree, relative: str) -> None:
    root, _directory = release_tree
    path = root / relative
    if relative == "pyproject.toml":
        path.write_text(path.read_text().replace('dynamic = ["version"]', 'version = "0.6.0a1"'))
    elif relative.endswith("__init__.py"):
        path.write_text(
            path.read_text().replace('distribution_version("pelicanbench")', '"0.6.0a1"')
        )
    else:
        path.write_text(json.dumps(json.loads(path.read_text()) | {"version": "0.6.0a1"}))
    with pytest.raises(ValueError):
        inputs.release_versions(root, IDENTITY["tag"])


@pytest.mark.parametrize("tag", ["v0.6.0-alpha.1", "v0.4.0", "0.4.0-alpha.1", "v0.4.0a1+local"])
def test_mismatched_or_unsupported_tag_is_rejected(release_tree, tag: str) -> None:
    with pytest.raises(ValueError):
        inputs.release_versions(release_tree[0], tag)


def test_version_check_never_imports_package_code(release_tree) -> None:
    root, _directory = release_tree
    path = root / "src/pelicanbench/__init__.py"
    path.write_text(path.read_text() + 'raise RuntimeError("must never execute")\n')
    _commit(root)
    assert inputs.release_versions(root, IDENTITY["tag"])["tag"] == IDENTITY["tag"]


def test_complete_source_and_artifact_handoff_round_trip(release_tree, tmp_path: Path) -> None:
    root, directory = release_tree
    prepared = inputs.handoff_receipt(root, directory, **IDENTITY)
    receipt = tmp_path / "handoff.json"
    receipt.write_text(json.dumps(prepared))
    inputs.verify_handoff(receipt, inputs.handoff_receipt(root, directory, **IDENTITY))
    assert {row["path"] for row in prepared["files"]} == {
        "package.whl",
        "package.tar.gz",
        "CITATION.cff",
        "codemeta.json",
        "PYTHON_DISTRIBUTION_SHA256SUMS",
        "complete-release/SHA256SUMS",
        "complete-release/evidence/receipt.json",
    }


@pytest.mark.parametrize("replacement", [None, "", "0", "01", "-1", "1.0", "2", "1\n2"])
def test_publication_retry_verifies_the_producing_build_attempt(
    release_tree, tmp_path: Path, replacement: str | None
) -> None:
    root, directory = release_tree
    workflow = (ROOT / ".github/workflows/release.yml").read_text()

    def command(name: str) -> str:
        step = workflow.split(f"      - name: {name}\n", 1)[1].split("\n      - ", 1)[0]
        return textwrap.dedent(step.split("        run: |\n", 1)[1])

    for relative in ("scripts/check_release_inputs.py", ".github/workflows/release.yml"):
        (root / relative).write_bytes((ROOT / relative).read_bytes())
    _commit(root)
    shutil.copytree(directory, root / "dist")
    output = tmp_path / "build-output"
    environment = {
        "PATH": str(Path(sys.executable).parent) + os.pathsep + os.defpath,
        "GITHUB_REPOSITORY": IDENTITY["repository"],
        "GITHUB_SHA": IDENTITY["commit"],
        "GITHUB_REF_NAME": IDENTITY["tag"],
        "GITHUB_RUN_ID": IDENTITY["run_id"],
        "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_OUTPUT": str(output),
        "RUNNER_TEMP": str(tmp_path / "runner"),
    }

    def execute(script: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", "-e", "-o", "pipefail", "-c", script],
            cwd=root,
            env=environment,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )

    sealed = execute(command("Seal the source and workflow identity with every distribution byte"))
    assert sealed.returncode == 0, sealed.stderr
    assert output.read_text() == "run-attempt=1\n"
    producing_attempt = dict(line.split("=", 1) for line in output.read_text().splitlines())[
        "run-attempt"
    ]
    downloaded = Path(environment["RUNNER_TEMP"]) / "release-inputs"
    shutil.copytree(root / "dist", downloaded / "dist")
    shutil.copytree(root / "artifacts", downloaded / "artifacts")
    environment["GITHUB_RUN_ATTEMPT"] = "2"
    environment["RELEASE_BUILD_ATTEMPT"] = producing_attempt if replacement is None else replacement
    verified = execute(
        command("Verify source identity, exact inventory and both checksum manifests")
    )
    assert verified.returncode == (0 if replacement is None else 1), verified.stderr
    if replacement is None:
        assert '"status": "verified"' in verified.stdout
    else:
        assert not verified.stdout
    assert "run-attempt: ${{ steps.handoff.outputs.run-attempt }}" in workflow
    assert "RELEASE_BUILD_ATTEMPT: ${{ needs.build.outputs.run-attempt }}" in workflow
    assert "artifact-ids: ${{ needs.build.outputs.artifact-id }}" in workflow
    assert "digest-mismatch: error" in workflow


@pytest.mark.parametrize("change", ["content", "missing", "extra"])
def test_checksum_manifests_reject_changed_artifacts(release_tree, change: str) -> None:
    root, directory = release_tree
    target = directory / "package.whl"
    if change == "content":
        target.write_bytes(b"substituted payload")
    elif change == "missing":
        target.unlink()
    else:
        (directory / "extra.whl").write_bytes(b"unexpected distribution")
    with pytest.raises(ValueError, match="checksum"):
        inputs.handoff_receipt(root, directory, **IDENTITY)


def test_recomputed_checksums_cannot_replace_the_original_handoff(
    release_tree, tmp_path: Path
) -> None:
    root, directory = release_tree
    receipt = tmp_path / "handoff.json"
    receipt.write_text(json.dumps(inputs.handoff_receipt(root, directory, **IDENTITY)))
    (directory / "complete-release/evidence/receipt.json").write_text('{"passed": false}\n')
    _checksums(directory)
    with pytest.raises(ValueError, match="handoff differs"):
        inputs.verify_handoff(receipt, inputs.handoff_receipt(root, directory, **IDENTITY))


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("repository", "other/project"),
        ("commit", "b" * 40),
        ("run_id", "456"),
        ("run_attempt", "2"),
    ],
)
def test_handoff_cannot_cross_repository_revision_or_run(
    release_tree, tmp_path: Path, field: str, replacement: str
) -> None:
    root, directory = release_tree
    receipt = tmp_path / "handoff.json"
    receipt.write_text(json.dumps(inputs.handoff_receipt(root, directory, **IDENTITY)))
    with pytest.raises(ValueError, match="handoff differs"):
        inputs.verify_handoff(
            receipt, inputs.handoff_receipt(root, directory, **(IDENTITY | {field: replacement}))
        )


def test_changed_publication_source_cannot_reuse_the_handoff(release_tree, tmp_path: Path) -> None:
    root, directory = release_tree
    receipt = tmp_path / "handoff.json"
    receipt.write_text(json.dumps(inputs.handoff_receipt(root, directory, **IDENTITY)))
    (root / "scripts/publish_github_release.py").write_text("# changed publisher\n")
    with pytest.raises(ValueError, match="clean source"):
        inputs.verify_handoff(receipt, inputs.handoff_receipt(root, directory, **IDENTITY))


@pytest.mark.parametrize("target", ["package.whl", "complete-release"])
def test_symlink_artifacts_are_rejected(release_tree, target: str) -> None:
    root, directory = release_tree
    (directory / "link").symlink_to(directory / target)
    with pytest.raises(ValueError, match="symlinks"):
        inputs.handoff_receipt(root, directory, **IDENTITY)


def test_checksum_manifest_paths_are_never_followed(release_tree) -> None:
    root, directory = release_tree
    (directory / "PYTHON_DISTRIBUTION_SHA256SUMS").write_text("0" * 64 + "  ../../outside\n")
    with pytest.raises(ValueError, match="checksum"):
        inputs.handoff_receipt(root, directory, **IDENTITY)


@pytest.mark.parametrize("script", ["check_release_inputs.py", "publish_github_release.py"])
def test_privileged_helpers_start_without_site_packages(script: str) -> None:
    completed = subprocess.run(
        [sys.executable, "-I", "-S", str(ROOT / "scripts" / script), "--help"],
        check=False,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert completed.returncode == 0, completed.stderr
    assert "usage:" in completed.stdout


@pytest.mark.parametrize(
    "name",
    [
        "SETUPTOOLS_SCM_PRETEND_VERSION",
        "SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PELICANBENCH",
        "SETUPTOOLS_SCM_PRETEND_METADATA",
        "SETUPTOOLS_SCM_OVERRIDES_FOR_PELICANBENCH",
    ],
)
def test_release_rejects_all_scm_environment_overrides(release_tree, monkeypatch, name):
    monkeypatch.setenv(name, "0.4.0a1")
    with pytest.raises(ValueError, match="environment overrides"):
        inputs.release_versions(release_tree[0], IDENTITY["tag"])


def test_release_rejects_tagged_but_dirty_source(release_tree):
    root, _ = release_tree
    (root / "unexpected.py").write_text("# untracked build input\n")
    with pytest.raises(ValueError, match="clean source"):
        inputs.release_versions(root, IDENTITY["tag"])


def test_release_rejects_a_tag_on_another_commit(release_tree):
    root, _ = release_tree
    _git(root, "commit", "--allow-empty", "-m", "untagged change")
    with pytest.raises(ValueError, match="checked-out commit"):
        inputs.release_versions(root, IDENTITY["tag"])


def test_git_environment_cannot_substitute_another_repository(release_tree, tmp_path, monkeypatch):
    root, _ = release_tree
    decoy = tmp_path / "decoy"
    shutil.copytree(root, decoy, ignore=shutil.ignore_patterns(".git"))
    _git(decoy, "init", "--quiet")
    _commit(decoy)
    _git(decoy, "tag", "v0.6.0-alpha.1")
    config = tmp_path / "redirecting-gitconfig"
    config.write_text(f"[core]\n worktree = {decoy}\n")
    for name, value in {
        "GIT_DIR": str(decoy / ".git"),
        "GIT_COMMON_DIR": str(decoy / ".git"),
        "GIT_WORK_TREE": str(root),
        "GIT_INDEX_FILE": str(decoy / ".git/index"),
        "GIT_CONFIG_GLOBAL": str(config),
        "GIT_CONFIG_SYSTEM": str(config),
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "core.worktree",
        "GIT_CONFIG_VALUE_0": str(decoy),
    }.items():
        monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match="existing exact tag"):
        inputs.release_versions(root, "v0.6.0-alpha.1")
    assert inputs.release_versions(root, IDENTITY["tag"])["python"] == "0.4.0a1"


def test_release_checks_support_legitimate_git_worktrees(release_tree, tmp_path):
    root, _ = release_tree
    worktree = tmp_path / "release-worktree"
    _git(root, "worktree", "add", "--quiet", "--detach", str(worktree), IDENTITY["tag"])
    assert (worktree / ".git").is_file()
    assert inputs.release_versions(worktree, IDENTITY["tag"])["python"] == "0.4.0a1"


@pytest.mark.parametrize("name", ["CITATION.cff", "codemeta.json"])
def test_generated_citation_version_drift_is_rejected(release_tree, name):
    root, directory = release_tree
    path = directory / name
    path.write_text(json.dumps(json.loads(path.read_text()) | {"version": "0.6.0a1"}))
    with pytest.raises(ValueError, match="does not agree"):
        inputs.distribution_versions(root, directory, IDENTITY["tag"])


def test_built_distributions_cannot_lie_about_the_tag(release_tree):
    root, directory = release_tree
    _distributions(directory, "0.6.0a1")
    with pytest.raises(ValueError, match="mismatched"):
        inputs.distribution_versions(root, directory, IDENTITY["tag"])


@pytest.mark.parametrize("name", ["package.whl", "package.tar.gz"])
def test_distribution_ambiguity_or_absence_is_rejected(release_tree, name):
    root, directory = release_tree
    path = directory / name
    duplicate = directory / f"duplicate-{name}"
    duplicate.write_bytes(path.read_bytes())
    with pytest.raises(ValueError, match="exactly one"):
        inputs.distribution_versions(root, directory, IDENTITY["tag"])
    duplicate.unlink()
    path.unlink()
    with pytest.raises(ValueError, match="exactly one"):
        inputs.distribution_versions(root, directory, IDENTITY["tag"])


def test_sdist_link_metadata_is_never_followed(release_tree):
    root, directory = release_tree
    with tarfile.open(directory / "package.tar.gz", "w:gz") as archive:
        member = tarfile.TarInfo("pelicanbench-0.4.0a1/PKG-INFO")
        member.type = tarfile.SYMTYPE
        member.linkname = "/etc/passwd"
        archive.addfile(member)
    with pytest.raises(ValueError, match="mismatched"):
        inputs.distribution_versions(root, directory, IDENTITY["tag"])


def test_distribution_metadata_limits_apply_before_reading(release_tree, monkeypatch):
    root, directory = release_tree
    monkeypatch.setattr(inputs, "MAX_METADATA_BYTES", 4)
    with pytest.raises(ValueError, match="oversized"):
        inputs.distribution_versions(root, directory, IDENTITY["tag"])


def test_release_metadata_cli_does_not_require_site_packages(release_tree, tmp_path):
    root, directory = release_tree
    generated = tmp_path / "generated"
    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            str(ROOT / "scripts/check_release_inputs.py"),
            "metadata",
            "--root",
            str(root),
            "--tag",
            IDENTITY["tag"],
            "--output",
            str(generated),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    assert completed.returncode == 0, completed.stderr
    for name in ("CITATION.cff", "codemeta.json"):
        assert json.loads((generated / name).read_text()) == json.loads(
            (directory / name).read_text()
        )
