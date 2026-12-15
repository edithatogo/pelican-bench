#!/usr/bin/env python3
"""Check release versions and the same-run artifact handoff using only the standard library."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import tomllib
from pathlib import Path
from typing import Any

METADATA_FILES = ("pyproject.toml", "src/pelicanbench/__init__.py", "CITATION.cff", "codemeta.json")
SOURCE_FILES = (
    *METADATA_FILES,
    ".github/workflows/release.yml",
    "scripts/check_release_inputs.py",
    "scripts/publish_github_release.py",
    "src/pelicanbench/io.py",
)
MAX_FILES = 4096
MAX_FILE_BYTES = 2 * 1024 * 1024 * 1024


def canonical_version(value: Any) -> str:
    """Recognize this project's stable and alpha/beta/RC release spellings."""
    if not isinstance(value, str):
        raise ValueError("release versions must be strings")
    number = r"(?:0|[1-9][0-9]*)"
    match = re.fullmatch(
        rf"({number}\.{number}\.{number})(?:(a|b|rc)({number})|-(alpha|beta|rc)\.({number}))?",
        value,
    )
    if match is None:
        raise ValueError("unsupported release version spelling")
    core, short, short_number, long, long_number = match.groups()
    phase = {"a": "alpha", "b": "beta", "rc": "rc"}.get(short, long)
    return core if phase is None else f"{core}-{phase}.{short_number or long_number}"


def release_versions(root: Path, tag: str) -> dict[str, str]:
    """Read metadata as data, including JSON-form CFF, without importing the package."""
    if not tag.startswith("v"):
        raise ValueError("release requires a version tag beginning with v")
    project = tomllib.loads((root / METADATA_FILES[0]).read_text(encoding="utf-8"))
    package = ast.parse((root / METADATA_FILES[1]).read_text(encoding="utf-8"))
    assignments = [
        node.value
        for node in package.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "__version__" for target in node.targets
        )
    ]
    if len(assignments) != 1 or not isinstance(assignments[0], ast.Constant):
        raise ValueError("package version must be one literal assignment")
    versions = {
        METADATA_FILES[0]: project["project"]["version"],
        METADATA_FILES[1]: assignments[0].value,
        METADATA_FILES[2]: json.loads((root / METADATA_FILES[2]).read_text())["version"],
        METADATA_FILES[3]: json.loads((root / METADATA_FILES[3]).read_text())["version"],
    }
    expected = canonical_version(tag[1:])
    if any(canonical_version(value) != expected for value in versions.values()):
        raise ValueError("tag, package, citation and CodeMeta versions do not agree")
    return versions | {"tag": tag}


def file_hash(path: Path) -> str:
    if path.is_symlink() or not path.is_file():
        raise ValueError("release inputs must be ordinary files")
    with path.open("rb") as stream:
        return "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()


def artifact_inventory(directory: Path) -> list[dict[str, Any]]:
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("release artifact directory must be an ordinary directory")
    rows = []
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError("release artifacts must not contain symlinks")
        if path.is_dir():
            continue
        size = path.stat().st_size
        if not path.is_file() or size > MAX_FILE_BYTES:
            raise ValueError("release artifacts must be bounded ordinary files")
        rows.append(
            {
                "path": path.relative_to(directory).as_posix(),
                "bytes": size,
                "sha256": file_hash(path),
            }
        )
        if len(rows) > MAX_FILES:
            raise ValueError("release artifact inventory exceeds its limit")
    if not rows:
        raise ValueError("release artifact inventory must be nonempty")
    return rows


def verify_checksums(directory: Path, rows: list[dict[str, Any]]) -> None:
    """Compare exact manifests without following any manifest-supplied paths."""
    for manifest, prefix in (
        ("PYTHON_DISTRIBUTION_SHA256SUMS", ""),
        ("complete-release/SHA256SUMS", "complete-release/"),
    ):
        members = [
            row
            for row in rows
            if row["path"] != manifest
            and (row["path"].startswith(prefix) if prefix else "/" not in row["path"])
        ]
        expected = "".join(
            f"{row['sha256'].removeprefix('sha256:')}  {row['path'].removeprefix(prefix)}\n"
            for row in members
        )
        target = directory / manifest
        if not members or target.stat().st_size > 1024 * 1024:
            raise ValueError("release checksum manifest is empty or oversized")
        if target.read_text(encoding="utf-8") != expected:
            raise ValueError("release checksum manifest does not match the complete file inventory")


def handoff_receipt(
    root: Path,
    directory: Path,
    *,
    repository: str,
    commit: str,
    tag: str,
    run_id: str,
    run_attempt: str,
) -> dict[str, Any]:
    if re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository) is None:
        raise ValueError("release repository must be owner/name")
    if re.fullmatch(r"[0-9a-f]{40}", commit) is None or any(
        re.fullmatch(r"[1-9][0-9]*", value) is None for value in (run_id, run_attempt)
    ):
        raise ValueError("release commit and workflow run identity must be explicit")
    versions = release_versions(root, tag)
    rows = artifact_inventory(directory)
    verify_checksums(directory, rows)
    return {
        "schema_version": "pelican-release-handoff/1",
        "repository": repository,
        "commit": commit,
        "tag": tag,
        "run_id": run_id,
        "run_attempt": run_attempt,
        "versions": versions,
        "source_files": {relative: file_hash(root / relative) for relative in SOURCE_FILES},
        "files": rows,
    }


def verify_handoff(receipt: Path, expected: dict[str, Any]) -> None:
    if receipt.is_symlink() or not receipt.is_file() or receipt.stat().st_size > 2 * 1024 * 1024:
        raise ValueError("release handoff receipt must be an ordinary bounded file")
    if json.loads(receipt.read_text(encoding="utf-8")) != expected:
        raise ValueError("release handoff differs from the source, workflow run or artifact bytes")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("versions", "seal", "verify"):
        command = commands.add_parser(name)
        command.add_argument("--root", type=Path, default=Path.cwd())
        command.add_argument("--tag", required=True)
        if name != "versions":
            command.add_argument("--repository", required=True)
            command.add_argument("--commit", required=True)
            command.add_argument("--run-id", required=True)
            command.add_argument("--run-attempt", required=True)
            command.add_argument("--asset-directory", type=Path, required=True)
            command.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "versions":
            result = release_versions(args.root, args.tag)
        else:
            if args.receipt.resolve().is_relative_to(args.asset_directory.resolve()):
                raise ValueError("handoff receipt must be outside the artifact inventory")
            result = handoff_receipt(
                args.root,
                args.asset_directory,
                repository=args.repository,
                commit=args.commit,
                tag=args.tag,
                run_id=args.run_id,
                run_attempt=args.run_attempt,
            )
            if args.command == "seal":
                args.receipt.parent.mkdir(parents=True, exist_ok=True)
                args.receipt.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
            else:
                verify_handoff(args.receipt, result)
            result = {"status": "verified", "command": args.command, "files": len(result["files"])}
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as error:
        parser.exit(1, f"release input verification failed: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
