"""Deterministic, evidence-rich release packaging for PelicanBench."""

from __future__ import annotations

import gzip
import hashlib
import os
import re
import shutil
import stat
import subprocess  # nosec B404
import sys
import tarfile
import tomllib
import zipfile
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from .assurance import evaluate_release_readiness
from .candidate import validate_candidate
from .ecosystem import audit_ecosystem, load_ecosystem_registry
from .io import content_hash, file_hash, read_json, write_json, write_jsonl
from .models import ArtifactRecord
from .pilot import load_tasks
from .prospective import ProspectivePilotPlan, build_prospective_pilot_plan
from .publication import build_publication_bundle
from .release_manifest import build_release_manifest
from .release_records import PackagedArtifact, ReleasePackageReceipt
from .timeutil import utc_now_iso
from .verification import (
    build_repository_verification_receipt,
    validate_repository_verification_receipt,
)
from .versioning import canonical_release_version, project_version, release_metadata


def _run(root: Path, *args: str) -> str:
    completed = subprocess.run(  # nosec B603
        list(args),
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _epoch() -> int:
    return int(os.environ.get("SOURCE_DATE_EPOCH", "1785628800"))


def _zip_datetime() -> tuple[int, int, int, int, int, int]:
    value = datetime.fromtimestamp(max(_epoch(), 315532800), tz=UTC)
    # ZIP timestamps have two-second resolution.
    return value.year, value.month, value.day, value.hour, value.minute, value.second // 2 * 2


def _tracked_paths(root: Path) -> list[Path]:
    output = _run(root, "git", "ls-files", "-z")
    return [root / value for value in output.split("\0") if value]


def _history_paths(root: Path) -> list[Path]:
    values = _tracked_paths(root)
    values.extend(
        path for path in (root / ".git").rglob("*") if path.is_file() or path.is_symlink()
    )
    return sorted(set(values), key=lambda path: path.relative_to(root).as_posix())


def _archive_bytes(path: Path) -> bytes:
    if path.is_symlink():
        return str(path.readlink()).encode()
    return path.read_bytes()


def _archive_path(project: Path, value: str | Path) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = project / path
    # ``absolute`` deliberately avoids resolving symlinks: archive identity must
    # preserve the tracked link rather than silently embedding its target.
    path = path.absolute()
    path.relative_to(project)
    return path


def create_deterministic_zip(
    root: str | Path,
    output: str | Path,
    paths: Iterable[str | Path],
    *,
    prefix: str,
) -> Path:
    project = Path(root).resolve()
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    timestamp = _zip_datetime()
    with zipfile.ZipFile(
        destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        archive_paths = sorted(
            (_archive_path(project, item) for item in paths),
            key=lambda item: item.relative_to(project).as_posix(),
        )
        for value in archive_paths:
            relative = value.relative_to(project).as_posix()
            info = zipfile.ZipInfo(f"{prefix.rstrip('/')}/{relative}", date_time=timestamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o120777 if value.is_symlink() else stat.S_IMODE(value.stat().st_mode)
            info.external_attr = (mode & 0xFFFF) << 16
            if value.is_symlink():
                info.create_system = 3
            archive.writestr(info, _archive_bytes(value))
    return destination


def create_deterministic_tar_gz(
    root: str | Path,
    output: str | Path,
    paths: Iterable[str | Path],
    *,
    prefix: str,
) -> Path:
    project = Path(root).resolve()
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    epoch = _epoch()
    with (
        destination.open("wb") as raw,
        gzip.GzipFile(
            filename="", mode="wb", fileobj=raw, mtime=epoch, compresslevel=9
        ) as compressed,
        tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive,
    ):
        archive_paths = sorted(
            (_archive_path(project, item) for item in paths),
            key=lambda item: item.relative_to(project).as_posix(),
        )
        for value in archive_paths:
            relative = value.relative_to(project).as_posix()
            info = archive.gettarinfo(value, arcname=f"{prefix.rstrip('/')}/{relative}")
            info.mtime = epoch
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            if value.is_symlink():
                archive.addfile(info)
            else:
                with value.open("rb") as handle:
                    archive.addfile(info, handle)
    return destination


def _record(directory: Path, path: Path, role: str) -> PackagedArtifact:
    return PackagedArtifact(
        path=path.relative_to(directory).as_posix(),
        sha256=_sha256(path),
        size_bytes=path.stat().st_size,
        role=role,
    )


def _copy_evidence(project: Path, destination: Path, relative: str) -> Path | None:
    source = project / relative
    if not source.is_file():
        return None
    target = destination / Path(relative).name
    shutil.copy2(source, target)
    return target


def _build_release_pilot_plan(project: Path) -> ProspectivePilotPlan:
    tasks = load_tasks(project / "benchmark/tasks/v1-candidate.jsonl")
    panel = read_json(project / "benchmark/models/prospective-panel.json")
    commitment = read_json(project / "benchmark/tasks/v1-candidate-commitment.json")
    return build_prospective_pilot_plan(
        tasks,
        panel,
        task_identity_commitment=str(commitment["commitment"]),
        replicates=3,
        base_seed=20260802,
    )


def _write_release_pilot_plan(
    plan: ProspectivePilotPlan,
    output: Path,
) -> tuple[Path, Path]:
    write_json(output, plan.summary())
    cells = output.with_name(output.stem + "-cells.jsonl")
    write_jsonl(cells, [item.as_dict() for item in plan.cells])
    return output, cells


def _validate_clean_clone_receipt(
    project: Path, source: Path, *, commit: str, tree: str
) -> tuple[dict[str, object], Path]:
    """Bind local E2 verification to this source tree and its retained evidence."""
    raw_value = read_json(source)
    if not isinstance(raw_value, dict):
        raise ValueError("clean-clone receipt must be a JSON object")
    value = cast("dict[str, object]", raw_value)
    expected = {
        "schema_version": "1.1.0",
        "verification": "local-clean-clone",
        "evidence_level": "E2",
        "empirical_claim": False,
        "independent_reproduction": False,
        "commit": commit,
        "tree": tree,
        "harness_result": "HARNESS_OK",
        "dependency_install": "uv-sync-locked-dev",
        "pyproject_sha256": file_hash(project / "pyproject.toml"),
        "lock_sha256": file_hash(project / "uv.lock"),
    }
    for key, expected_value in expected.items():
        if value.get(key) != expected_value or (
            isinstance(expected_value, bool) and value.get(key) is not expected_value
        ):
            raise ValueError(f"clean-clone receipt has missing or mismatched {key}")
    raw_environment = value.get("environment")
    if not isinstance(raw_environment, dict):
        raise ValueError("clean-clone receipt has invalid environment binding")
    environment = cast("dict[str, object]", raw_environment)
    if (
        not isinstance(environment.get("python"), str)
        or not isinstance(environment.get("platform"), str)
        or not isinstance(environment.get("packages"), list)
        or not environment["packages"]
        or value.get("environment_digest") != content_hash(environment)
    ):
        raise ValueError("clean-clone receipt has invalid environment binding")
    log_name = value.get("harness_log")
    if (
        not isinstance(log_name, str)
        or Path(log_name).name != log_name
        or not log_name.endswith(".log")
    ):
        raise ValueError("clean-clone harness log must be a sibling .log file")
    log = source.parent / log_name
    if (
        not log.resolve().is_relative_to(source.parent.resolve())
        or not log.is_file()
        or value.get("harness_log_sha256") != file_hash(log)
    ):
        raise ValueError("clean-clone harness log is missing, unsafe or changed")
    if log.read_text(encoding="utf-8").rstrip().splitlines()[-1:] != ["HARNESS_OK"]:
        raise ValueError("clean-clone harness log lacks successful completion")
    return value, log


def _validate_clean_clone_replay(source: Path, receipt: dict[str, object]) -> Path:
    """Verify the bounded, retained replay manifest and every declared artifact."""
    source = source.resolve()
    result = receipt.get("replay_result_hash")
    artifacts = receipt.get("replay_artifacts")
    if (
        not isinstance(result, str)
        or re.fullmatch(r"sha256:[0-9a-f]{64}", result) is None
        or not isinstance(artifacts, list)
        or not artifacts
        or type(receipt.get("source_date_epoch")) is not int
    ):
        raise ValueError("clean-clone receipt lacks valid replay evidence")
    artifact_values = cast("list[object]", artifacts)
    directory_name = receipt.get("replay_directory")
    if (
        not isinstance(directory_name, str)
        or not directory_name.endswith(".replay")
        or Path(directory_name).name != directory_name
        or "\\" in directory_name
        or "\0" in directory_name
    ):
        raise ValueError("clean-clone replay directory must be a sibling .replay directory")
    replay_directory = source.parent / directory_name
    if (
        replay_directory.is_symlink()
        or not replay_directory.is_dir()
        or not replay_directory.resolve().is_relative_to(source.parent)
    ):
        raise ValueError("clean-clone replay directory is missing, unsafe or mismatched")
    replay_root = replay_directory.resolve()
    manifest_path = replay_root / "run-manifest.json"
    if (
        manifest_path.is_symlink()
        or not manifest_path.is_file()
        or not 0 < manifest_path.stat().st_size <= 8 * 1024 * 1024
        or receipt.get("replay_manifest_sha256") != file_hash(manifest_path)
    ):
        raise ValueError("clean-clone replay manifest is missing, changed or oversized")
    manifest_value = read_json(manifest_path)
    if not isinstance(manifest_value, dict):
        raise ValueError("clean-clone replay manifest must be an object")
    manifest = cast("dict[str, object]", manifest_value)
    if manifest.get("result_hash") != result or manifest.get("artifacts") != artifact_values:
        raise ValueError("clean-clone replay manifest does not match its receipt")
    if len(artifact_values) > 1_000:
        raise ValueError("clean-clone replay artifact count exceeds its bounded budget")
    records = [ArtifactRecord.model_validate(artifact, strict=True) for artifact in artifact_values]
    if sum(artifact.bytes for artifact in records) > 256 * 1024 * 1024:
        raise ValueError("clean-clone replay artifact bytes exceed their bounded budget")
    if len({artifact.path for artifact in records}) != len(records):
        raise ValueError("clean-clone replay artifact paths must be unique")
    for artifact in records:
        relative = Path(artifact.path)
        if (
            not relative.parts
            or relative.is_absolute()
            or ".." in relative.parts
            or artifact.path != relative.as_posix()
            or "\\" in artifact.path
            or "\0" in artifact.path
        ):
            raise ValueError("clean-clone replay artifact path must be canonical and relative")
        retained = replay_root / relative
        if (
            retained.is_symlink()
            or not retained.resolve().is_relative_to(replay_root)
            or not retained.is_file()
            or retained.stat().st_size != artifact.bytes
            or file_hash(retained) != artifact.sha256
        ):
            raise ValueError("clean-clone replay artifact is missing, unsafe or changed")
    return replay_root


def compare_clean_clone_receipts(
    root: str | Path, receipts: Iterable[str | Path]
) -> dict[str, object]:
    """Compare source-bound fixture replay on distinct observed platforms as E2 evidence."""
    project = Path(root).resolve()
    commit = _run(project, "git", "rev-parse", "HEAD")
    tree = _run(project, "git", "rev-parse", "HEAD^{tree}")
    paths = [Path(path).resolve() for path in receipts]
    if len(paths) < 2 or len(set(paths)) != len(paths):
        raise ValueError("clean-clone comparison requires at least two distinct receipts")
    values: list[dict[str, object]] = []
    platforms: set[str] = set()
    for path in paths:
        value, _ = _validate_clean_clone_receipt(project, path, commit=commit, tree=tree)
        raw_environment = value["environment"]
        if not isinstance(raw_environment, dict):
            raise ValueError("clean-clone receipt has invalid environment binding")
        environment = cast("dict[str, object]", raw_environment)
        platforms.add(str(environment["platform"]))
        _validate_clean_clone_replay(path, value)
        values.append(value)
    if len(platforms) < 2:
        raise ValueError("clean-clone comparison requires distinct observed platforms")
    for value in values[1:]:
        for key in ("source_date_epoch", "replay_result_hash", "replay_artifacts"):
            if value[key] != values[0][key]:
                raise ValueError(f"clean-clone replay differs between environments: {key}")
    return {
        "schema_version": "1.0.0",
        "verification": "cross-environment-clean-clone",
        "commit": commit,
        "tree": tree,
        "evidence_level": "E2",
        "empirical_claim": False,
        "independent_reproduction": False,
        "passed": True,
        "replay_artifacts_verified": True,
        "replay_result_hash": values[0]["replay_result_hash"],
        "receipts": [
            {
                "file": path.name,
                "sha256": file_hash(path),
                "replay_manifest_sha256": value["replay_manifest_sha256"],
                "environment_digest": value["environment_digest"],
                "environment": value["environment"],
            }
            for path, value in zip(paths, values, strict=True)
        ],
        "limitations": [
            "Technical fixture reproduction on observed platforms; not independent study evidence.",
            "Native operating systems are observed runner images, not immutable release images.",
        ],
    }


def build_release_package(
    root: str | Path,
    output_directory: str | Path,
    *,
    version: str,
    tag: str,
    profile: str = "v0.4-alpha",
    clean_clone_receipt: str | Path = "artifacts/clean-clone-receipt.json",
    overwrite: bool = False,
) -> ReleasePackageReceipt:
    project = Path(root).resolve()
    output = Path(output_directory).resolve()
    if project.is_relative_to(output) or output.is_relative_to(project / ".git"):
        raise ValueError("release destination must not contain the checkout or Git metadata")
    if output.exists() and any(output.iterdir()) and not overwrite:
        raise FileExistsError(f"release destination is not empty: {output}")

    status = _run(project, "git", "status", "--porcelain=v1", "--untracked-files=all")
    if status:
        raise RuntimeError("release packaging requires a clean Git working tree")
    commit = _run(project, "git", "rev-parse", "HEAD")
    tree = _run(project, "git", "rev-parse", "HEAD^{tree}")
    tag_commit = _run(project, "git", "rev-list", "-n", "1", tag)
    if tag_commit != commit:
        raise RuntimeError(f"tag {tag} does not point at HEAD")
    readiness = evaluate_release_readiness(project, profile=profile)
    if not readiness.ready:
        raise RuntimeError(f"release profile is not ready: {profile}")
    tracked = _tracked_paths(project)
    if any(path.is_relative_to(output) for path in tracked):
        raise ValueError("release destination must not contain tracked source files")

    clean_source = Path(clean_clone_receipt)
    if not clean_source.is_absolute():
        clean_source = project / clean_source
    clean_source = clean_source.resolve()
    if clean_source.is_relative_to(output):
        raise ValueError("clean-clone evidence must be outside the release destination")
    clean_value, clean_log = _validate_clean_clone_receipt(
        project, clean_source, commit=commit, tree=tree
    )
    clean_replay = (
        _validate_clean_clone_replay(clean_source, clean_value)
        if "replay_directory" in clean_value
        else None
    )
    if clean_log.resolve().is_relative_to(output) or (
        clean_replay is not None
        and (clean_replay.is_relative_to(output) or output.is_relative_to(clean_replay))
    ):
        raise ValueError("clean-clone retained evidence must not overlap the release destination")
    software_version = project_version(
        tomllib.loads((project / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    )
    if (
        not tag.startswith("v")
        or canonical_release_version(tag[1:]) != software_version
        or canonical_release_version(version) != software_version
    ):
        raise ValueError("release tag, package version and installed software version must agree")
    release_metadata(project, software_version)
    if output.exists() and any(output.iterdir()):
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)

    prefix = f"pelican-bench-{version}"
    history = _history_paths(project)
    source_zip = create_deterministic_zip(
        project, output / f"{prefix}-source.zip", tracked, prefix=prefix
    )
    source_tar = create_deterministic_tar_gz(
        project, output / f"{prefix}-source.tar.gz", tracked, prefix=prefix
    )
    history_zip = create_deterministic_zip(
        project, output / f"{prefix}-with-git.zip", history, prefix=prefix
    )
    history_tar = create_deterministic_tar_gz(
        project, output / f"{prefix}-with-git.tar.gz", history, prefix=prefix
    )
    bundle = output / f"{prefix}.bundle"
    subprocess.run(["git", "bundle", "create", str(bundle), "--all"], cwd=project, check=True)  # nosec B603, B607
    subprocess.run(  # nosec B603, B607
        ["git", "bundle", "verify", str(bundle)],
        cwd=project,
        check=True,
        capture_output=True,
    )

    ecosystem_path = output / "ecosystem-audit.json"
    ecosystem = audit_ecosystem(
        project,
        load_ecosystem_registry(project / "benchmark/integrations/ecosystem-registry.json"),
    )
    write_json(ecosystem_path, ecosystem.as_dict())

    pilot_path = output / "v1-candidate-execution-plan.json"
    pilot = _build_release_pilot_plan(project)
    _, pilot_cells_path = _write_release_pilot_plan(pilot, pilot_path)

    candidate_validation_path = output / "v1-candidate-validation.json"
    candidate_validation = validate_candidate(project)
    if not candidate_validation.passed:
        raise RuntimeError("candidate benchmark validation failed during release packaging")
    write_json(candidate_validation_path, candidate_validation.as_dict())

    evidence_directory = output / "evidence"
    evidence_directory.mkdir(parents=True, exist_ok=True)
    evidence_files: list[Path] = []
    for relative in (
        "artifacts/scorer-challenge-report.json",
        "artifacts/svg-fuzz-report.json",
        "artifacts/renderer-bridge.json",
        "artifacts/quality-gate.json",
        "artifacts/test-taxonomy.json",
        "artifacts/mutation-smoke.json",
        "artifacts/static-audit.json",
        "artifacts/prose-audit.json",
        "artifacts/toolchain-preflight.json",
        "coverage.xml",
        "benchmark/evidence/snapshots/castillo-2026-empirical-nlp-report.json",
        "benchmark/evidence/snapshots/castillo-2026-design-coverage.json",
        "benchmark/evidence/snapshots/model-qualification-plan.json",
        "benchmark/evidence/snapshots/judge-qualification-plan.json",
        "benchmark/human-calibration/study-spec.json",
    ):
        copied = _copy_evidence(project, evidence_directory, relative)
        if copied is not None:
            evidence_files.append(copied)

    clean_target = output / "clean-clone-receipt.json"
    shutil.copy2(clean_source, clean_target)
    clean_log_target = output / clean_log.name
    shutil.copy2(clean_log, clean_log_target)
    evidence_files.append(clean_log_target)
    if clean_replay is not None:
        replay_paths = [Path("run-manifest.json")]
        replay_paths.extend(
            Path(ArtifactRecord.model_validate(item).path)
            for item in cast(list[object], clean_value["replay_artifacts"])
        )
        replay_target = output / clean_replay.name
        for relative in replay_paths:
            target = replay_target / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(clean_replay / relative, target)
        # Keep nested names together when the publication hand-off flattens evidence files.
        replay_archive = create_deterministic_zip(
            replay_target,
            output / "clean-clone-replay.zip",
            replay_paths,
            prefix=clean_replay.name,
        )
        evidence_files.append(replay_archive)

    # Build the publication hand-off before the release manifest so its content hash is
    # included as release evidence.
    publication_directory = output / "publication-bundle"
    publication = build_publication_bundle(
        project,
        publication_directory,
        include_artifacts=(*tuple(evidence_files), clean_target),
        software_version=software_version,
    )
    publication_paths = [path for path in publication_directory.rglob("*") if path.is_file()]
    publication_zip = create_deterministic_zip(
        publication_directory,
        output / f"{prefix}-publication-bundle.zip",
        publication_paths,
        prefix=f"{prefix}-publication-bundle",
    )

    # Generate the dependency-aware SBOM through the repository's single source of truth.
    sbom_path = output / f"{prefix}.spdx.json"
    env = dict(os.environ)
    env["PYTHONPATH"] = str(project / "src")
    subprocess.run(  # nosec B603
        [sys.executable, "scripts/generate_sbom.py", "--output", str(sbom_path)],
        cwd=project,
        env=env,
        check=True,
        capture_output=True,
    )

    manifest_path = output / "release-manifest.json"
    manifest = build_release_manifest(
        project,
        profile=profile,
        tag=tag,
        artifacts=(
            sbom_path,
            ecosystem_path,
            candidate_validation_path,
            pilot_path,
            pilot_cells_path,
            publication_zip,
            clean_target,
            *evidence_files,
        ),
    )
    write_json(manifest_path, manifest)

    verification_path = output / "repository-verification-receipt.json"
    receipt = build_repository_verification_receipt(
        project,
        profile=profile,
        revision=commit,
        coverage_path=project / "coverage.xml",
        artifact_paths=(
            manifest_path,
            sbom_path,
            ecosystem_path,
            publication_zip,
            clean_target,
            *evidence_files,
        ),
    )
    validate_repository_verification_receipt(
        receipt,
        project / "benchmark/schemas/repository-verification-receipt.schema.json",
    )
    write_json(verification_path, receipt.model_dump(mode="json", exclude_none=True))

    artifacts = (
        _record(output, source_zip, "source-archive"),
        _record(output, source_tar, "source-archive"),
        _record(output, history_zip, "full-history-archive"),
        _record(output, history_tar, "full-history-archive"),
        _record(output, bundle, "git-bundle"),
        _record(output, publication_zip, "publication-bundle"),
        _record(output, sbom_path, "sbom"),
        _record(output, manifest_path, "release-manifest"),
        _record(output, verification_path, "verification-receipt"),
        _record(output, ecosystem_path, "ecosystem-audit"),
        _record(output, candidate_validation_path, "candidate-validation"),
        _record(output, pilot_path, "prospective-pilot-plan"),
        _record(output, pilot_cells_path, "prospective-pilot-cells"),
        _record(output, clean_target, "clean-clone-receipt"),
        *tuple(_record(output, item, "validation-evidence") for item in evidence_files),
    )
    package_hash = content_hash([item.model_dump(mode="json") for item in artifacts])
    qa = ReleasePackageReceipt(
        generated_at=utc_now_iso(),
        version=version,
        profile=profile,
        tag=tag,
        commit=commit,
        tree=tree,
        git_clean=True,
        tag_points_at_head=True,
        assurance_ready=True,
        ecosystem_audit_passed=ecosystem.passed,
        verification_result=receipt.result,
        clean_clone_result=str(clean_value.get("harness_result", "unknown")),
        pilot_cells=pilot.cell_count,
        pilot_ready_cells=pilot.ready_cell_count,
        pilot_qualification_required_cells=pilot.qualification_required_cell_count,
        publication_bundle_hash=publication.bundle_hash,
        external_writes_executed=publication.external_writes_executed,
        artifacts=tuple(artifacts),
        package_hash=package_hash,
        limitations=(
            "No GitHub or Hugging Face remote write is implied by local packaging.",
            "The clean clone used a fresh locked Python environment and remains technical E2 evidence.",
            (
                "First-party candidate models remain qualification-required "
                "and no prospective benchmark result is included."
            ),
            "No human participant data have been collected.",
        ),
    )
    qa_path = output / "release-qa-receipt.json"
    write_json(qa_path, qa.model_dump(mode="json"))

    checksum_paths = sorted(
        path for path in output.rglob("*") if path.is_file() and path != output / "SHA256SUMS"
    )
    (output / "SHA256SUMS").write_text(
        "\n".join(
            f"{_sha256(path)}  {path.relative_to(output).as_posix()}" for path in checksum_paths
        )
        + "\n",
        encoding="utf-8",
    )
    return qa
