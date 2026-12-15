#!/usr/bin/env python3
"""Rehearse bounded recovery of contract bytes from an exact existing Git tag.

This does not appoint a steward, restore a published release package, or claim
independent operational acceptance. It never executes code from the old tag.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import platform
import re
import subprocess  # nosec B404
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

from jsonschema import Draft202012Validator

PATHS = (
    "benchmark/schemas",
    "benchmark/tasks/public-anchor.jsonl",
    "data/fixtures/historical-observations.jsonl",
    "docs/release-policy.md",
)
MAX_ARCHIVE_BYTES = 16 * 1024 * 1024
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_FILES = 256


def _git(root: Path, *args: str) -> bytes:
    return subprocess.run(  # nosec B603, B607
        ["git", *args], cwd=root, check=True, capture_output=True, timeout=120
    ).stdout


def _safe_name(name: str) -> str:
    path = PurePosixPath(name)
    if (
        path.is_absolute()
        or not path.parts
        or ".." in path.parts
        or "\\" in name
        or path.as_posix() != name.rstrip("/")
    ):
        raise ValueError("unsafe archive member path")
    return path.as_posix()


def verify_archive(payload: bytes, expected: dict[str, str]) -> dict[str, bytes]:
    """Verify all bytes and paths before any archive member reaches the filesystem."""
    if not expected or len(expected) > MAX_FILES:
        raise ValueError("expected archive inventory must be nonempty and bounded")
    if len(payload) > MAX_ARCHIVE_BYTES:
        raise ValueError("archive exceeds byte limit")
    files: dict[str, bytes] = {}
    names: set[str] = set()
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:") as archive:
        for index, member in enumerate(archive):
            if index >= MAX_FILES * 2:
                raise ValueError("archive exceeds member limit")
            name = _safe_name(member.name)
            if name in names:
                raise ValueError("duplicate archive member")
            names.add(name)
            if member.isdir():
                if not any(path.startswith(name + "/") for path in expected):
                    raise ValueError("unexpected archive directory")
                continue
            if not member.isfile() or member.issparse():
                raise ValueError("archive accepts only ordinary files and directories")
            if name not in expected:
                raise ValueError("unexpected archive member")
            if member.size > MAX_FILE_BYTES:
                raise ValueError("archive member exceeds byte limit")
            handle = archive.extractfile(member)
            if handle is None:
                raise ValueError("archive member has no bytes")
            data = handle.read(MAX_FILE_BYTES + 1)
            # Git object identity is checked in addition to SHA-256 receipt hashes.
            digest = hashlib.sha1(  # nosec B324
                f"blob {len(data)}\0".encode() + data, usedforsecurity=False
            ).hexdigest()
            if len(data) != member.size or digest != expected[name]:
                raise ValueError(f"archive bytes differ from tagged blob: {name}")
            files[name] = data
    if files.keys() != expected.keys():
        raise ValueError("archive is missing tagged files")
    return files


def _local_references_only(value: Any) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key in {"$ref", "$dynamicRef"} and (
                not isinstance(child, str) or not child.startswith("#")
            ):
                raise ValueError("external schema resolution is forbidden during recovery")
            _local_references_only(child)
    elif isinstance(value, list):
        for child in value:
            _local_references_only(child)


def validate_restored_contracts(files: dict[str, bytes]) -> dict[str, Any]:
    validators: dict[str, Draft202012Validator] = {}
    for path, payload in files.items():
        if path.startswith("benchmark/schemas/") and path.endswith(".schema.json"):
            schema = json.loads(payload)
            _local_references_only(schema)
            Draft202012Validator.check_schema(schema)
            validators[path] = Draft202012Validator(schema)
    if not validators:
        raise ValueError("archive contains no contract schemas")
    pairs = (
        ("benchmark/tasks/public-anchor.jsonl", "benchmark/schemas/benchmark-task.schema.json"),
        (
            "data/fixtures/historical-observations.jsonl",
            "benchmark/schemas/historical-observation.schema.json",
        ),
    )
    fixtures = []
    for fixture_path, schema_path in pairs:
        validator = validators[schema_path]
        rows = [json.loads(line) for line in files[fixture_path].splitlines() if line.strip()]
        if not rows:
            raise ValueError("retained fixture must not be empty")
        for row in rows:
            validator.validate(row)
            negative = dict(row)
            del negative[validator.schema["required"][0]]
            if validator.is_valid(negative):
                raise ValueError("archived schema accepted a missing required field")
        fixtures.append(
            {
                "path": fixture_path,
                "schema": schema_path,
                "accepted": len(rows),
                "rejected": len(rows),
            }
        )
    return {"schemas_validated": len(validators), "fixtures": fixtures}


def rehearse(root: Path, tag: str, expected_commit: str, output: Path) -> dict[str, Any]:
    if re.fullmatch(r"[0-9a-f]{40}", expected_commit) is None:
        raise ValueError("expected commit must be an exact SHA-1 commit identifier")
    ref = f"refs/tags/{tag}"
    _git(root, "check-ref-format", ref)
    commit = _git(root, "rev-parse", "--verify", ref + "^{commit}").decode().strip()
    if commit != expected_commit:
        raise ValueError("tag no longer matches the expected commit")
    tag_object = _git(root, "rev-parse", "--verify", ref).decode().strip()
    tree = _git(root, "rev-parse", "--verify", commit + "^{tree}").decode().strip()
    inventory: dict[str, str] = {}
    for row in _git(root, "ls-tree", "-rz", commit, "--", *PATHS).split(b"\0"):
        if not row:
            continue
        metadata, encoded_path = row.split(b"\t", 1)
        mode, kind, blob = metadata.decode().split()
        path = _safe_name(encoded_path.decode())
        if mode not in {"100644", "100755"} or kind != "blob":
            raise ValueError("contract recovery inventory contains a non-regular file")
        inventory[path] = blob
    if output.exists():
        raise FileExistsError("recovery output must be a new directory; preserve previous receipts")
    # Write Git's archive to a temporary file so object hydration does not create
    # partial evidence in the requested destination. No old code is executed.
    with tempfile.TemporaryDirectory(prefix="pelican-contract-recovery-") as temporary:
        archive_path = Path(temporary) / "contracts.tar"
        _git(root, "archive", "--format=tar", f"--output={archive_path}", commit, "--", *PATHS)
        with archive_path.open("rb") as handle:
            archive = handle.read(MAX_ARCHIVE_BYTES + 1)
    files = verify_archive(archive, inventory)
    validation = validate_restored_contracts(files)
    records = [
        {
            "path": path,
            "git_blob": inventory[path],
            "sha256": hashlib.sha256(payload).hexdigest(),
            "bytes": len(payload),
        }
        for path, payload in sorted(files.items())
    ]
    receipt = {
        "schema_version": "contract-source-recovery-v1",
        "status": "source-archive-fixture-verified",
        "evidence_level": "E2",
        "tag": tag,
        "tag_object": tag_object,
        "commit": commit,
        "tree": tree,
        "archive_sha256": hashlib.sha256(archive).hexdigest(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "environment": {"python": platform.python_version(), "platform": platform.platform()},
        "files": records,
        "validation": validation,
        "independent_operator": False,
        "published_release_package_recovered": False,
        "limitations": [
            "Fresh source archive from an existing tag; no previously published package receipt.",
            "Fixture recovery only; no independent human operator or backup steward appointment.",
            "All selected tagged schemas checked; retained task and historical fixtures replayed.",
            "No historical code execution, release promotion, remote writes or normative changes.",
        ],
    }
    output.mkdir(parents=True)
    (output / "contracts.tar").write_bytes(archive)
    for path, payload in files.items():
        target = output / "restored" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    (output / "receipt.json").write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--tag", required=True)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(rehearse(args.root, args.tag, args.expected_commit, args.output), indent=2))


if __name__ == "__main__":
    main()
