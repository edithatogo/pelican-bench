"""Deterministic study-protocol lock verification."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from .io import file_hash, read_json, write_json


@dataclass(frozen=True, slots=True)
class ProtocolVerification:
    valid: bool
    checked_files: int
    missing_files: tuple[str, ...]
    mismatched_files: tuple[str, ...]
    errors: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["missing_files"] = list(self.missing_files)
        value["mismatched_files"] = list(self.mismatched_files)
        value["errors"] = list(self.errors)
        return value


def _workspace_path(project: Path, relative: object) -> Path:
    if not isinstance(relative, str) or not relative or "\\" in relative:
        raise ValueError("protocol paths must be nonempty workspace-relative paths")
    path = PurePosixPath(relative)
    if path.is_absolute() or ".." in path.parts or path.as_posix() != relative:
        raise ValueError("protocol paths must be canonical workspace-relative paths")
    source = project / relative
    if not source.resolve().is_relative_to(project.resolve()):
        raise ValueError("protocol path escapes the workspace")
    return source


def write_study_protocol_lock(root: str | Path, output: str | Path) -> Path:
    """Regenerate the authoritative lock from its repository source specification."""

    project = Path(root)
    spec = read_json(project / "benchmark/protocol/lock-spec.json")
    candidate = read_json(_workspace_path(project, spec["candidate_commitment_path"]))
    files = []
    for relative in spec["files"]:
        source = _workspace_path(project, relative)
        if not source.is_file():
            raise FileNotFoundError(f"locked protocol file is missing: {relative}")
        files.append(
            {
                "bytes": source.stat().st_size,
                "path": str(relative),
                "sha256": file_hash(source),
            }
        )
    value = {
        "amendment_ledger_hash": file_hash(_workspace_path(project, spec["amendments_path"])),
        "candidate_release": spec["candidate_release"],
        "files": files,
        "generated_at": spec.get("generated_at", "2026-08-03T00:00:00Z"),
        "protocol_id": "pelicanbench-v1-study-protocol",
        "protocol_revision": spec["protocol_revision"],
        "schema_version": spec["schema_version"],
        "task_identity_commitment": candidate["commitment"],
    }
    return write_json(output, value)


def verify_study_protocol(
    root: str | Path, lock: str | Path | Mapping[str, Any]
) -> ProtocolVerification:
    """Verify a complete current protocol against its independent source specification.

    Historical locks remain usable with their matching historical checkout. A partial
    or empty caller-supplied list cannot stand in for the current protocol contract.
    """

    project = Path(root)
    value = read_json(lock) if isinstance(lock, (str, Path)) else dict(lock)
    records = value.get("files")
    if not isinstance(records, list):
        raise ValueError("study protocol lock files must be an array")
    spec = read_json(project / "benchmark/protocol/lock-spec.json")
    expected_paths = spec.get("files")
    if (
        not isinstance(expected_paths, list)
        or not expected_paths
        or not all(isinstance(path, str) for path in expected_paths)
        or len(set(expected_paths)) != len(expected_paths)
    ):
        raise ValueError("protocol source specification must contain unique nonempty file paths")
    for path in expected_paths:
        _workspace_path(project, path)
    candidate = read_json(_workspace_path(project, spec["candidate_commitment_path"]))
    expected_metadata = {
        "schema_version": spec["schema_version"],
        "protocol_id": "pelicanbench-v1-study-protocol",
        "protocol_revision": spec["protocol_revision"],
        "candidate_release": spec["candidate_release"],
        "task_identity_commitment": candidate["commitment"],
        "amendment_ledger_hash": file_hash(_workspace_path(project, spec["amendments_path"])),
    }
    errors = [
        f"protocol metadata mismatch: {key}"
        for key, expected in expected_metadata.items()
        if value.get(key) != expected
    ]
    missing: list[str] = []
    mismatched: list[str] = []
    observed_paths: list[str] = []
    for record in records:
        if not isinstance(record, Mapping):
            raise ValueError("protocol file records must be objects")
        relative = record.get("path")
        source = _workspace_path(project, relative)
        if not isinstance(relative, str):  # narrowed by the path validation above
            raise ValueError("protocol path must be a string")
        size = record.get("bytes")
        digest = record.get("sha256")
        if type(size) is not int or size < 0:
            raise ValueError("protocol byte length must be a nonnegative integer")
        if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            raise ValueError("protocol digest must be a prefixed SHA-256")
        observed_paths.append(relative)
        if not source.is_file():
            missing.append(relative)
            continue
        if source.stat().st_size != size or file_hash(source) != digest:
            mismatched.append(relative)
    if not observed_paths or set(observed_paths) != set(expected_paths):
        errors.append("protocol file set does not match its source specification")
    if len(observed_paths) != len(set(observed_paths)):
        errors.append("protocol contains duplicate file records")
    return ProtocolVerification(
        valid=not missing and not mismatched and not errors,
        checked_files=len(records),
        missing_files=tuple(missing),
        mismatched_files=tuple(mismatched),
        errors=tuple(errors),
    )


__all__ = ["ProtocolVerification", "verify_study_protocol", "write_study_protocol_lock"]
