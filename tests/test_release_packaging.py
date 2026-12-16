from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from pelicanbench.io import content_hash, file_hash, write_json
from pelicanbench.release_packaging import (
    _validate_clean_clone_receipt,
    compare_clean_clone_receipts,
    create_deterministic_tar_gz,
    create_deterministic_zip,
)
from pelicanbench.release_records import PackagedArtifact, ReleasePackageReceipt


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _clean_clone_evidence(root: Path, receipt: Path) -> dict[str, object]:
    (root / "pyproject.toml").write_text(
        '[project]\nname = "pelicanbench"\nversion = "0.3.0a1"\n', encoding="utf-8"
    )
    (root / "uv.lock").write_text("fixture lock\n", encoding="utf-8")
    log = receipt.with_name(receipt.name + ".log")
    log.write_text("fixture checks\nHARNESS_OK\n", encoding="utf-8")
    environment = {
        "python": "3.14",
        "platform": "test fixture",
        "packages": [{"name": "pelicanbench", "version": "0.3.0a1"}],
    }
    value = {
        "schema_version": "1.1.0",
        "verification": "local-clean-clone",
        "evidence_level": "E2",
        "empirical_claim": False,
        "independent_reproduction": False,
        "commit": "a" * 40,
        "tree": "b" * 40,
        "harness_result": "HARNESS_OK",
        "harness_log": log.name,
        "harness_log_sha256": file_hash(log),
        "dependency_install": "uv-sync-locked-dev",
        "pyproject_sha256": file_hash(root / "pyproject.toml"),
        "lock_sha256": file_hash(root / "uv.lock"),
        "environment": environment,
        "environment_digest": content_hash(environment),
    }
    write_json(receipt, value)
    return value


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("schema_version", "1.0.0"),
        ("verification", "self-asserted"),
        ("commit", "c" * 40),
        ("tree", "d" * 40),
        ("harness_result", "failed"),
        ("dependency_install", "ambient-environment"),
        ("pyproject_sha256", "sha256:" + "0" * 64),
        ("lock_sha256", "sha256:" + "0" * 64),
        ("environment_digest", "sha256:" + "0" * 64),
        ("environment", {}),
        ("evidence_level", "E4"),
        ("empirical_claim", True),
        ("empirical_claim", 0),
        ("independent_reproduction", True),
        ("harness_log", "../outside.log"),
        ("harness_log", "receipt.json"),
        ("harness_log_sha256", "sha256:" + "0" * 64),
    ],
)
def test_clean_clone_rejects_mismatched_or_promoted_evidence(
    tmp_path: Path, field: str, replacement: object
):
    receipt = tmp_path / "receipt.json"
    value = _clean_clone_evidence(tmp_path, receipt)
    value[field] = replacement
    write_json(receipt, value)
    with pytest.raises(ValueError, match="clean-clone"):
        _validate_clean_clone_receipt(tmp_path, receipt, commit="a" * 40, tree="b" * 40)


def test_clean_clone_requires_retained_successful_log(tmp_path: Path):
    receipt = tmp_path / "receipt.json"
    value = _clean_clone_evidence(tmp_path, receipt)
    accepted, log = _validate_clean_clone_receipt(tmp_path, receipt, commit="a" * 40, tree="b" * 40)
    assert accepted == value
    log.write_text("HARNESS_OK\nsubsequent failure\n", encoding="utf-8")
    value["harness_log_sha256"] = file_hash(log)
    write_json(receipt, value)
    with pytest.raises(ValueError, match="successful completion"):
        _validate_clean_clone_receipt(tmp_path, receipt, commit="a" * 40, tree="b" * 40)
    log.unlink()
    with pytest.raises(ValueError, match="missing, unsafe or changed"):
        _validate_clean_clone_receipt(tmp_path, receipt, commit="a" * 40, tree="b" * 40)


def _comparison_evidence(tmp_path: Path, monkeypatch) -> list[Path]:
    from pelicanbench import release_packaging as rp

    monkeypatch.setattr(
        rp, "_run", lambda _root, *_args: "b" * 40 if _args[-1] == "HEAD^{tree}" else "a" * 40
    )
    paths = [tmp_path / "linux.json", tmp_path / "macos.json"]
    for path, platform in zip(paths, ("Linux", "Darwin"), strict=True):
        value = _clean_clone_evidence(tmp_path, path)
        environment = value["environment"]
        assert isinstance(environment, dict)
        environment["platform"] = platform
        replay = path.with_name(path.name + ".replay")
        replay.mkdir()
        artifact = replay / "fixture.svg"
        artifact.write_text("<svg/>\n", encoding="utf-8")
        value.update(
            environment_digest=content_hash(environment),
            source_date_epoch=1785628800,
            replay_result_hash="sha256:" + "d" * 64,
            replay_directory=replay.name,
            replay_artifacts=[
                {
                    "path": "fixture.svg",
                    "media_type": "image/svg+xml",
                    "sha256": file_hash(artifact),
                    "bytes": artifact.stat().st_size,
                }
            ],
        )
        manifest = replay / "run-manifest.json"
        write_json(
            manifest,
            {"result_hash": value["replay_result_hash"], "artifacts": value["replay_artifacts"]},
        )
        value["replay_manifest_sha256"] = file_hash(manifest)
        write_json(path, value)
    return paths


def test_compare_clean_clones_preserves_technical_evidence_boundary(tmp_path: Path, monkeypatch):
    paths = _comparison_evidence(tmp_path, monkeypatch)
    report = compare_clean_clone_receipts(tmp_path, paths)
    assert report["passed"] is True
    assert report["evidence_level"] == "E2"
    assert report["independent_reproduction"] is False
    assert report["empirical_claim"] is False
    assert len(report["receipts"]) == 2


@pytest.mark.parametrize(
    "mutation",
    [
        "duplicate",
        "single",
        "same-platform",
        "replay",
        "artifacts",
        "epoch",
        "missing",
        "invalid-artifact",
    ],
)
def test_compare_clean_clones_rejects_incomplete_or_incompatible_receipts(
    tmp_path: Path, monkeypatch, mutation: str
):
    paths = _comparison_evidence(tmp_path, monkeypatch)
    value = json.loads(paths[1].read_text())
    if mutation == "duplicate":
        paths[1] = paths[0]
    elif mutation == "single":
        paths.pop()
    elif mutation == "same-platform":
        value["environment"]["platform"] = "Linux"
        value["environment_digest"] = content_hash(value["environment"])
    elif mutation == "replay":
        value["replay_result_hash"] = "sha256:" + "f" * 64
    elif mutation == "artifacts":
        value["replay_artifacts"][0]["bytes"] = 101
    elif mutation == "epoch":
        value["source_date_epoch"] += 1
    elif mutation == "missing":
        del value["replay_result_hash"]
    else:
        value["replay_artifacts"][0]["sha256"] = "not-a-digest"
    if mutation not in {"duplicate", "single"}:
        write_json(paths[1], value)
    with pytest.raises(ValueError):
        compare_clean_clone_receipts(tmp_path, paths)


def test_clean_clone_rejects_log_escape_and_metadata_only_success(tmp_path: Path):
    root = tmp_path / "repo"
    root.mkdir()
    receipt = root / "receipt.json"
    value = _clean_clone_evidence(root, receipt)
    log = root / str(value["harness_log"])
    outside = tmp_path / "outside.log"
    outside.write_bytes(log.read_bytes())
    log.unlink()
    log.symlink_to(outside)
    with pytest.raises(ValueError, match="unsafe"):
        _validate_clean_clone_receipt(root, receipt, commit="a" * 40, tree="b" * 40)
    write_json(receipt, {"harness_result": "HARNESS_OK"})
    with pytest.raises(ValueError, match="schema_version"):
        _validate_clean_clone_receipt(root, receipt, commit="a" * 40, tree="b" * 40)
    write_json(receipt, ["HARNESS_OK"])
    with pytest.raises(ValueError, match="JSON object"):
        _validate_clean_clone_receipt(root, receipt, commit="a" * 40, tree="b" * 40)


def test_rejected_verification_preserves_existing_release(tmp_path: Path, monkeypatch):
    from types import SimpleNamespace

    from pelicanbench import release_packaging as rp

    root = tmp_path / "repo"
    root.mkdir()
    output = tmp_path / "release"
    output.mkdir()
    previous = output / "previous.txt"
    previous.write_text("retained", encoding="utf-8")
    receipt = root / "receipt.json"
    value = _clean_clone_evidence(root, receipt)
    value["commit"] = "c" * 40
    write_json(receipt, value)

    def current_revision(_root: Path, *args: str) -> str:
        if "status" in args:
            return ""
        return "b" * 40 if "HEAD^{tree}" in args else "a" * 40

    monkeypatch.setattr(rp, "_run", current_revision)
    monkeypatch.setattr(
        rp, "evaluate_release_readiness", lambda *_args, **_kw: SimpleNamespace(ready=True)
    )
    with pytest.raises(ValueError, match="commit"):
        rp.build_release_package(
            root, output, version="0.4", tag="v0.4", clean_clone_receipt=receipt, overwrite=True
        )
    assert previous.read_text(encoding="utf-8") == "retained"


def test_deterministic_archive_helpers(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1785542400")
    root = tmp_path / "root"
    root.mkdir()
    first = root / "a.txt"
    second = root / "nested/b.txt"
    second.parent.mkdir()
    first.write_text("alpha\n", encoding="utf-8")
    second.write_text("beta\n", encoding="utf-8")
    paths = [first, second]

    zip_a = create_deterministic_zip(root, tmp_path / "a.zip", paths, prefix="bundle")
    zip_b = create_deterministic_zip(root, tmp_path / "b.zip", reversed(paths), prefix="bundle")
    tar_a = create_deterministic_tar_gz(root, tmp_path / "a.tar.gz", paths, prefix="bundle")
    tar_b = create_deterministic_tar_gz(
        root, tmp_path / "b.tar.gz", reversed(paths), prefix="bundle"
    )
    assert _digest(zip_a) == _digest(zip_b)
    assert _digest(tar_a) == _digest(tar_b)


@pytest.mark.parametrize(
    ("version", "tag"),
    [
        ("0.3.0-alpha.1", "v0.4.0-alpha.1"),
        ("0.4.0a1", "v0.3.0a1"),
        ("0.3.0a1", "0.3.0a1"),
        ("0.3.0a1.dev1", "v0.3.0a1"),
    ],
)
def test_release_version_mismatch_preserves_existing_package(
    tmp_path: Path, monkeypatch, version: str, tag: str
):
    from types import SimpleNamespace

    from pelicanbench import release_packaging as rp

    root = tmp_path / "repo"
    root.mkdir()
    receipt = root / "receipt.json"
    _clean_clone_evidence(root, receipt)
    output = tmp_path / "release"
    output.mkdir()
    sentinel = output / "prior.txt"
    sentinel.write_text("retained")

    def current_revision(_root: Path, *args: str) -> str:
        if "status" in args:
            return ""
        return "b" * 40 if "HEAD^{tree}" in args else "a" * 40

    monkeypatch.setattr(rp, "_run", current_revision)
    monkeypatch.setattr(rp, "_tracked_paths", lambda _root: [])
    monkeypatch.setattr(
        rp, "evaluate_release_readiness", lambda *_args, **_kw: SimpleNamespace(ready=True)
    )
    with pytest.raises(ValueError, match="release"):
        rp.build_release_package(
            root, output, version=version, tag=tag, clean_clone_receipt=receipt, overwrite=True
        )
    assert sentinel.read_text() == "retained"


def test_release_package_receipt_schema_shape(root: Path):
    artifact = PackagedArtifact(path="a.zip", sha256="a" * 64, size_bytes=1, role="source")
    receipt = ReleasePackageReceipt(
        generated_at="2026-08-01T00:00:00Z",
        version="0.3.0-alpha.1",
        profile="v0.3-alpha",
        tag="v0.3.0-alpha.1",
        commit="b" * 40,
        tree="c" * 40,
        git_clean=True,
        tag_points_at_head=True,
        assurance_ready=True,
        ecosystem_audit_passed=True,
        verification_result="pass",
        clean_clone_result="HARNESS_OK",
        pilot_cells=297,
        pilot_ready_cells=99,
        pilot_qualification_required_cells=198,
        publication_bundle_hash="sha256:" + "d" * 64,
        artifacts=(artifact,),
        package_hash="sha256:" + "e" * 64,
        limitations=("fixture",),
    )
    schema = json.loads(
        (root / "benchmark/schemas/release-package-receipt.schema.json").read_text()
    )
    assert schema["title"] == "ReleasePackageReceipt"
    assert receipt.external_writes_executed is False


def test_archive_helpers_preserve_symlinks_and_reject_outside_paths(tmp_path: Path, monkeypatch):
    import tarfile
    import zipfile

    from pelicanbench.release_packaging import _archive_path

    monkeypatch.setenv("SOURCE_DATE_EPOCH", "0")
    root = tmp_path / "root"
    root.mkdir()
    target = root / "target.txt"
    target.write_text("target\n", encoding="utf-8")
    link = root / "link.txt"
    link.symlink_to("target.txt")

    zip_path = create_deterministic_zip(root, tmp_path / "links.zip", [link], prefix="bundle")
    with zipfile.ZipFile(zip_path) as archive:
        info = archive.getinfo("bundle/link.txt")
        assert info.create_system == 3
        assert archive.read(info) == b"target.txt"
        assert info.compress_type == zipfile.ZIP_DEFLATED

    tar_path = create_deterministic_tar_gz(root, tmp_path / "links.tar.gz", [link], prefix="bundle")
    with tarfile.open(tar_path, "r:gz") as archive:
        info = archive.getmember("bundle/link.txt")
        assert info.issym()
        assert info.linkname == "target.txt"

    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    try:
        _archive_path(root.resolve(), outside)
    except ValueError:
        pass
    else:  # pragma: no cover - assertion guard
        raise AssertionError("outside paths must be rejected")


def test_history_paths_and_copy_evidence(tmp_path: Path, monkeypatch):
    from pelicanbench import release_packaging as rp

    root = tmp_path / "repo"
    root.mkdir()
    tracked = root / "tracked.txt"
    tracked.write_text("tracked", encoding="utf-8")
    git_file = root / ".git/objects/aa/object"
    git_file.parent.mkdir(parents=True)
    git_file.write_text("object", encoding="utf-8")
    monkeypatch.setattr(rp, "_tracked_paths", lambda _root: [tracked])
    assert rp._history_paths(root) == [git_file, tracked]

    destination = tmp_path / "evidence"
    destination.mkdir()
    copied = rp._copy_evidence(root, destination, "tracked.txt")
    assert copied is not None and copied.read_text(encoding="utf-8") == "tracked"
    assert rp._copy_evidence(root, destination, "absent.json") is None


def test_release_package_guards(tmp_path: Path, monkeypatch):
    from types import SimpleNamespace

    import pytest

    from pelicanbench import release_packaging as rp

    root = tmp_path / "repo"
    root.mkdir()
    output = tmp_path / "delivery"
    output.mkdir()
    (output / "existing").write_text("x", encoding="utf-8")
    with pytest.raises(FileExistsError):
        rp.build_release_package(root, output, version="x", tag="vX")

    output = tmp_path / "empty"
    monkeypatch.setattr(rp, "_run", lambda _root, *args: "dirty" if args[1] == "status" else "")
    with pytest.raises(RuntimeError, match="clean Git"):
        rp.build_release_package(root, output, version="x", tag="vX")

    def mismatch(_root: Path, *args: str) -> str:
        command = " ".join(args)
        if "status" in command:
            return ""
        if "HEAD^{tree}" in command:
            return "b" * 40
        if "rev-list" in command:
            return "c" * 40
        return "a" * 40

    monkeypatch.setattr(rp, "_run", mismatch)
    with pytest.raises(RuntimeError, match="does not point at HEAD"):
        rp.build_release_package(root, output, version="x", tag="vX")

    def clean(_root: Path, *args: str) -> str:
        command = " ".join(args)
        if "status" in command:
            return ""
        if "HEAD^{tree}" in command:
            return "b" * 40
        return "a" * 40

    monkeypatch.setattr(rp, "_run", clean)
    monkeypatch.setattr(
        rp, "evaluate_release_readiness", lambda *_args, **_kwargs: SimpleNamespace(ready=False)
    )
    with pytest.raises(RuntimeError, match="not ready"):
        rp.build_release_package(root, output, version="x", tag="vX")


def test_build_release_package_happy_path(tmp_path: Path, monkeypatch):
    from types import SimpleNamespace

    from pelicanbench import release_packaging as rp
    from pelicanbench.verification import RepositoryVerificationReceipt, VerificationCheck

    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1785542400")
    root = tmp_path / "repo"
    root.mkdir()
    tracked = root / "README.md"
    tracked.write_text("# fixture\n", encoding="utf-8")
    link = root / "README-link.md"
    link.symlink_to("README.md")
    git_marker = root / ".git/objects/fixture"
    git_marker.parent.mkdir(parents=True)
    git_marker.write_text("history", encoding="utf-8")
    artifacts = root / "artifacts"
    artifacts.mkdir()
    (artifacts / "scorer-challenge-report.json").write_text('{"passed":true}\n', encoding="utf-8")
    # Leave the fuzz report absent to exercise optional evidence handling.
    (artifacts / "renderer-bridge.json").write_text('{"passed":true}\n', encoding="utf-8")
    clean_receipt = artifacts / "clean-clone-receipt.json"
    clean_value = _clean_clone_evidence(root, clean_receipt)
    (root / "CITATION.cff").write_text('{"title": "fixture"}\n', encoding="utf-8")
    (root / "codemeta.json").write_text('{"name": "fixture"}\n', encoding="utf-8")
    replay = artifacts / "original-receipt.json.replay"
    replay.mkdir()
    replay_file = replay / "fixture.svg"
    replay_file.write_text("<svg/>\n", encoding="utf-8")
    (replay / "unlisted.txt").write_text("not release evidence", encoding="utf-8")
    replay_artifacts = [
        {
            "path": "fixture.svg",
            "media_type": "image/svg+xml",
            "sha256": file_hash(replay_file),
            "bytes": replay_file.stat().st_size,
        }
    ]
    write_json(
        replay / "run-manifest.json",
        {"result_hash": "sha256:" + "d" * 64, "artifacts": replay_artifacts},
    )
    clean_value.update(
        replay_directory=replay.name,
        replay_manifest_sha256=file_hash(replay / "run-manifest.json"),
        replay_result_hash="sha256:" + "d" * 64,
        replay_artifacts=replay_artifacts,
        source_date_epoch=1785628800,
    )
    write_json(clean_receipt, clean_value)
    (root / "coverage.xml").write_text(
        '<?xml version="1.0"?><coverage line-rate="0.95" branch-rate="0.91"/>',
        encoding="utf-8",
    )

    commit = "a" * 40
    tree_sha = "b" * 40

    def fake_run(_root: Path, *args: str) -> str:
        command = " ".join(args)
        if "status" in command:
            return ""
        if "HEAD^{tree}" in command:
            return tree_sha
        return commit

    monkeypatch.setattr(rp, "_run", fake_run)
    monkeypatch.setattr(rp, "_tracked_paths", lambda _root: [tracked, link])
    monkeypatch.setattr(rp, "_history_paths", lambda _root: [tracked, link, git_marker])
    monkeypatch.setattr(
        rp,
        "evaluate_release_readiness",
        lambda *_args, **_kwargs: SimpleNamespace(ready=True),
    )
    monkeypatch.setattr(rp, "load_ecosystem_registry", lambda _path: object())

    class DummyEcosystem:
        passed = True

        @staticmethod
        def as_dict() -> dict[str, object]:
            return {"passed": True, "asset_count": 1}

    monkeypatch.setattr(rp, "audit_ecosystem", lambda *_args, **_kwargs: DummyEcosystem())
    pilot = SimpleNamespace(
        cell_count=3,
        ready_cell_count=1,
        qualification_required_cell_count=2,
    )
    monkeypatch.setattr(rp, "_build_release_pilot_plan", lambda _root: pilot)

    def write_pilot(_plan: object, output: Path):
        rp.write_json(output, {"cell_count": 3})
        cells = output.with_name(output.stem + "-cells.jsonl")
        cells.write_text('{"cell_id":"cell:fixture"}\n', encoding="utf-8")
        return output, cells

    monkeypatch.setattr(rp, "_write_release_pilot_plan", write_pilot)
    candidate_report = SimpleNamespace(passed=True, as_dict=lambda: {"passed": True})
    monkeypatch.setattr(rp, "validate_candidate", lambda _root: candidate_report)

    publication_hash = "sha256:" + "d" * 64

    def build_publication(
        _root: Path,
        destination: Path,
        *,
        include_artifacts: tuple[Path, ...],
        software_version: str,
    ):
        assert software_version == "0.3.0a1"
        destination.mkdir(parents=True)
        (destination / "README.md").write_text("publication\n", encoding="utf-8")
        (destination / "inputs.json").write_text(
            json.dumps([path.name for path in include_artifacts]) + "\n",
            encoding="utf-8",
        )
        return SimpleNamespace(bundle_hash=publication_hash, external_writes_executed=False)

    monkeypatch.setattr(rp, "build_publication_bundle", build_publication)

    def fake_subprocess_run(args, **kwargs):
        if args[:3] == ["git", "bundle", "create"]:
            Path(args[3]).write_bytes(b"bundle")
        elif len(args) >= 2 and args[1] == "scripts/generate_sbom.py":
            output_arg = Path(args[args.index("--output") + 1])
            output_arg.write_text('{"spdxVersion":"SPDX-2.3"}\n', encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")

    monkeypatch.setattr(rp.subprocess, "run", fake_subprocess_run)
    monkeypatch.setattr(
        rp,
        "build_release_manifest",
        lambda *_args, **_kwargs: {"schema_version": "fixture", "profile": "v0.3-alpha"},
    )
    verification = RepositoryVerificationReceipt(
        repository="edithatogo/pelican-bench",
        revision=commit,
        generated_at="2026-08-01T00:00:00Z",
        result="pass",
        checks=(VerificationCheck(name="fixture", result="pass"),),
    )
    monkeypatch.setattr(
        rp, "build_repository_verification_receipt", lambda *_args, **_kwargs: verification
    )
    monkeypatch.setattr(
        rp, "validate_repository_verification_receipt", lambda *_args, **_kwargs: None
    )

    output = tmp_path / "delivery"
    output.mkdir()
    (output / "stale").write_text("replace me", encoding="utf-8")
    receipt = rp.build_release_package(
        root,
        output,
        version="0.3.0-alpha.1",
        tag="v0.3.0-alpha.1",
        clean_clone_receipt=clean_receipt,
        overwrite=True,
    )

    assert receipt.commit == commit
    assert receipt.tree == tree_sha
    assert receipt.clean_clone_result == "HARNESS_OK"
    assert receipt.pilot_cells == 3
    assert receipt.publication_bundle_hash == publication_hash
    assert receipt.external_writes_executed is False
    assert (output / replay.name / "fixture.svg").read_bytes() == replay_file.read_bytes()
    assert not (output / replay.name / "unlisted.txt").exists()
    assert (output / "clean-clone-replay.zip").is_file()
    assert any(item.path == "clean-clone-replay.zip" for item in receipt.artifacts)
    assert (output / "release-qa-receipt.json").is_file()
    assert (output / "SHA256SUMS").is_file()
    assert (output / "pelican-bench-0.3.0-alpha.1.bundle").read_bytes() == b"bundle"
    assert "release-qa-receipt.json" in (output / "SHA256SUMS").read_text(encoding="utf-8")


@pytest.mark.parametrize("destination", ["checkout", "parent", "git"])
def test_release_destination_cannot_delete_repository(tmp_path: Path, destination: str):
    from pelicanbench.release_packaging import build_release_package

    project = tmp_path / "repo"
    project.mkdir()
    sentinel = project / "source.txt"
    sentinel.write_text("preserved", encoding="utf-8")
    output = {"checkout": project, "parent": tmp_path, "git": project / ".git"}[destination]
    with pytest.raises(ValueError, match="checkout or Git metadata"):
        build_release_package(project, output, version="test", tag="test", overwrite=True)
    assert sentinel.read_text() == "preserved"


def test_release_destination_cannot_overwrite_tracked_source(tmp_path: Path, monkeypatch):
    from types import SimpleNamespace

    from pelicanbench import release_packaging as rp

    project = tmp_path / "repo"
    source = project / "src"
    source.mkdir(parents=True)
    sentinel = source / "tracked.py"
    sentinel.write_text("preserved", encoding="utf-8")
    monkeypatch.setattr(rp, "_run", lambda _root, *args: "" if "status" in args else "a" * 40)
    monkeypatch.setattr(rp, "_tracked_paths", lambda _root: [sentinel])
    monkeypatch.setattr(
        rp, "evaluate_release_readiness", lambda *_args, **_kwargs: SimpleNamespace(ready=True)
    )
    with pytest.raises(ValueError, match="tracked source"):
        rp.build_release_package(project, source, version="test", tag="test", overwrite=True)
    assert sentinel.read_text() == "preserved"


def test_release_destination_preserves_retained_replay(tmp_path: Path, monkeypatch):
    from types import SimpleNamespace

    from pelicanbench import release_packaging as rp

    paths = _comparison_evidence(tmp_path, monkeypatch)
    monkeypatch.setattr(
        rp,
        "_run",
        lambda _root, *args: (
            "" if "status" in args else "b" * 40 if args[-1] == "HEAD^{tree}" else "a" * 40
        ),
    )
    monkeypatch.setattr(rp, "_tracked_paths", lambda _root: [])
    monkeypatch.setattr(
        rp, "evaluate_release_readiness", lambda *_args, **_kwargs: SimpleNamespace(ready=True)
    )
    replay = paths[0].with_name(paths[0].name + ".replay")
    with pytest.raises(ValueError, match="retained evidence"):
        rp.build_release_package(
            tmp_path,
            replay,
            version="test",
            tag="test",
            clean_clone_receipt=paths[0],
            overwrite=True,
        )
    assert (replay / "fixture.svg").read_text() == "<svg/>\n"
