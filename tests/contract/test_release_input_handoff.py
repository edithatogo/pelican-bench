from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import textwrap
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
    (root / "pyproject.toml").write_text('[project]\nversion = "0.4.0a1"\n')
    (root / "src/pelicanbench/__init__.py").write_text('__version__ = "0.4.0a1"\n')
    for relative in ("CITATION.cff", "codemeta.json"):
        (root / relative).write_text(json.dumps({"version": "0.4.0-alpha.1"}))
    (directory / "complete-release/evidence").mkdir(parents=True)
    (directory / "package.whl").write_bytes(b"prepared distribution")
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
    path.write_text(path.read_text().replace("0.4.0", "0.6.0"))
    with pytest.raises(ValueError, match="do not agree"):
        inputs.release_versions(root, IDENTITY["tag"])


@pytest.mark.parametrize("tag", ["v0.6.0-alpha.1", "v0.4.0", "0.4.0-alpha.1", "v0.4.0a1+local"])
def test_mismatched_or_unsupported_tag_is_rejected(release_tree, tag: str) -> None:
    with pytest.raises(ValueError):
        inputs.release_versions(release_tree[0], tag)


def test_version_check_never_imports_package_code(release_tree) -> None:
    root, _directory = release_tree
    path = root / "src/pelicanbench/__init__.py"
    path.write_text(path.read_text() + 'raise RuntimeError("must never execute")\n')
    assert inputs.release_versions(root, IDENTITY["tag"])["tag"] == IDENTITY["tag"]


def test_complete_source_and_artifact_handoff_round_trip(release_tree, tmp_path: Path) -> None:
    root, directory = release_tree
    prepared = inputs.handoff_receipt(root, directory, **IDENTITY)
    receipt = tmp_path / "handoff.json"
    receipt.write_text(json.dumps(prepared))
    inputs.verify_handoff(receipt, inputs.handoff_receipt(root, directory, **IDENTITY))
    assert {row["path"] for row in prepared["files"]} == {
        "package.whl",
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
    with pytest.raises(ValueError, match="handoff differs"):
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
