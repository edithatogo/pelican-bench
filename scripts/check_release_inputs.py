#!/usr/bin/env python3
"""Check release versions and the same-run artifact handoff using only the standard library."""

from __future__ import annotations

import argparse
import ast
import email.parser
import email.policy
import hashlib
import json
import os
import re

# Git calls below use fixed read-only argv and the trusted release toolchain.
import subprocess  # nosec B404
import tarfile
import tomllib
import zipfile
from pathlib import Path
from typing import Any

METADATA_FILES = ("pyproject.toml", "src/pelicanbench/__init__.py", "CITATION.cff", "codemeta.json")
SOURCE_FILES = (
    *METADATA_FILES,
    ".github/workflows/release.yml",
    "scripts/check_release_inputs.py",
    "scripts/publish_github_release.py",
    "scripts/check_installed_wheel.sh",
    "scripts/generate_sbom.py",
    "src/pelicanbench/io.py",
    "src/pelicanbench/versioning.py",
    "src/pelicanbench/release_manifest.py",
    "src/pelicanbench/release_packaging.py",
    "src/pelicanbench/publication.py",
)
MAX_FILES = 4096
MAX_FILE_BYTES = 2 * 1024 * 1024 * 1024
MAX_METADATA_BYTES = 1024 * 1024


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


def python_version(tag: str) -> str:
    """Normalize supported release tags without importing a build backend or project code."""
    if not tag.startswith("v"):
        raise ValueError("release requires a version tag beginning with v")
    canonical = canonical_version(tag[1:])
    return re.sub(
        r"-(alpha|beta|rc)\.([0-9]+)$",
        lambda match: {"alpha": "a", "beta": "b", "rc": "rc"}[match[1]] + match[2],
        canonical,
    )


def _git(root: Path, *arguments: str) -> str:
    environment = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    environment.update(
        {
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_SYSTEM": os.devnull,
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
        }
    )
    completed = subprocess.run(  # nosec B603, B607
        ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=" + os.devnull, *arguments],
        cwd=root,
        env=environment,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if completed.returncode:
        raise ValueError("release version requires a complete checkout and an existing exact tag")
    return completed.stdout.strip()


def release_versions(root: Path, tag: str) -> dict[str, str]:
    """Verify the tag authority without importing the package or any build backend."""
    expected = python_version(tag)
    if any(name.startswith("SETUPTOOLS_SCM_") for name in os.environ):
        raise ValueError("release version must not use SCM environment overrides")
    project = tomllib.loads((root / METADATA_FILES[0]).read_text(encoding="utf-8"))
    metadata = project["project"]
    source = project.get("tool", {}).get("hatch", {}).get("version", {})
    if (
        metadata.get("name") != "pelicanbench"
        or "version" in metadata
        or "version" not in metadata.get("dynamic", [])
        or source.get("source") != "vcs"
        or "fallback-version" in source
        or "fallback_version" in source.get("raw-options", {})
    ):
        raise ValueError("Python version must come from the dynamic Git version authority")
    package = ast.parse((root / METADATA_FILES[1]).read_text(encoding="utf-8"))
    handlers = [
        node
        for node in package.body
        if isinstance(node, ast.FunctionDef) and node.name == "__getattr__"
    ]
    expected_handler = ast.parse(
        "def __getattr__(name: str) -> str:\n"
        '    if name == "__version__":\n'
        '        return distribution_version("pelicanbench")\n'
        '    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")\n'
    ).body[0]
    imported = any(
        isinstance(node, ast.ImportFrom)
        and node.module == "importlib.metadata"
        and any(
            alias.name == "version" and alias.asname == "distribution_version"
            for alias in node.names
        )
        for node in package.body
    )
    assigned = any(
        (
            isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "__version__"
                for target in node.targets
            )
        )
        or (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "__version__"
            and node.value is not None
        )
        for node in package.body
    )
    if (
        not imported
        or assigned
        or len(handlers) != 1
        or ast.dump(handlers[0]) != ast.dump(expected_handler)
    ):
        raise ValueError("runtime version must read the installed distribution metadata")
    for relative in METADATA_FILES[2:]:
        document = json.loads((root / relative).read_text(encoding="utf-8"))
        if not isinstance(document, dict) or "version" in document:
            raise ValueError("repository citation metadata must be a version-free object")
    if Path(_git(root, "rev-parse", "--show-toplevel")).resolve() != root.resolve():
        raise ValueError("release source must be the checkout root")
    if _git(root, "rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("release version requires complete Git history")
    if _git(root, "rev-parse", "HEAD") != _git(
        root, "rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}"
    ):
        raise ValueError("release tag does not identify the checked-out commit")
    if _git(root, "status", "--porcelain=v1", "--untracked-files=all"):
        raise ValueError("release version requires a clean source checkout")
    return {"python": expected, "citation": expected, "codemeta": expected, "tag": tag}


def generated_metadata(root: Path, tag: str) -> dict[str, dict[str, Any]]:
    """Fill release fields in version-free templates without changing tracked source."""
    version = release_versions(root, tag)["python"]
    return {
        name: json.loads((root / name).read_text(encoding="utf-8")) | {"version": version}
        for name in METADATA_FILES[2:]
    }


def _metadata_version(payload: bytes, expected: str) -> None:
    message = email.parser.BytesParser(policy=email.policy.default).parsebytes(payload)
    if message.get_all("Name") != ["pelicanbench"] or message.get_all("Version") != [expected]:
        raise ValueError("distribution metadata does not agree with the release tag")


def _sdist_metadata(path: Path, expected: str) -> bytes:
    """Stream the source archive with bounded members and total uncompressed bytes."""
    payloads: list[bytes] = []
    total = 0
    with tarfile.open(path, "r|gz") as sdist:
        for count, member in enumerate(sdist, 1):
            total += member.size
            if count > MAX_FILES or total > MAX_FILE_BYTES:
                raise ValueError("source distribution exceeds its bounded inventory")
            if not member.name.endswith("/PKG-INFO"):
                continue
            if (
                member.name != f"pelicanbench-{expected}/PKG-INFO"
                or not member.isfile()
                or member.size > MAX_METADATA_BYTES
                or payloads
            ):
                raise ValueError("source metadata is ambiguous, oversized or mismatched")
            stream = sdist.extractfile(member)
            if stream is None:
                raise ValueError("source distribution metadata is unreadable")
            with stream:
                payloads.append(stream.read(MAX_METADATA_BYTES + 1))
    if len(payloads) != 1:
        raise ValueError("source distribution metadata is missing")
    return payloads[0]


def distribution_versions(root: Path, directory: Path, tag: str) -> dict[str, str]:
    """Read wheel/sdist metadata as bounded data; never execute or extract distributions."""
    expected = python_version(tag)
    versions: dict[str, str] = {}
    for extension in (".whl", ".tar.gz"):
        paths = list(directory.glob(f"*{extension}"))
        if len(paths) != 1 or paths[0].is_symlink() or not paths[0].is_file():
            raise ValueError("release requires exactly one ordinary wheel and source distribution")
        path = paths[0]
        if path.stat().st_size > MAX_FILE_BYTES:
            raise ValueError("distribution exceeds its bounded size limit")
        if extension == ".whl":
            with zipfile.ZipFile(path) as wheel:
                inventory = wheel.infolist()
                members = [
                    item for item in inventory if item.filename.endswith(".dist-info/METADATA")
                ]
                if (
                    len(inventory) > MAX_FILES
                    or len(members) != 1
                    or members[0].filename != f"pelicanbench-{expected}.dist-info/METADATA"
                    or members[0].file_size > MAX_METADATA_BYTES
                ):
                    raise ValueError(
                        "wheel metadata is missing, ambiguous, oversized or mismatched"
                    )
                payload = wheel.read(members[0])
        else:
            payload = _sdist_metadata(path, expected)
        _metadata_version(payload, expected)
        versions[path.name] = expected
    for name, document in generated_metadata(root, tag).items():
        path = directory / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_METADATA_BYTES:
            raise ValueError("generated release citation metadata is missing, unsafe or oversized")
        if json.loads(path.read_text(encoding="utf-8")) != document:
            raise ValueError(
                "generated release citation metadata does not agree with the release tag"
            )
        versions[name] = expected
    return versions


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
    distributions = distribution_versions(root, directory, tag)
    return {
        "schema_version": "pelican-release-handoff/2",
        "repository": repository,
        "commit": commit,
        "tag": tag,
        "run_id": run_id,
        "run_attempt": run_attempt,
        "versions": versions,
        "distribution_versions": distributions,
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
    for name in ("versions", "metadata", "distributions", "seal", "verify"):
        command = commands.add_parser(name)
        command.add_argument("--root", type=Path, default=Path.cwd())
        command.add_argument("--tag", required=True)
        if name == "metadata":
            command.add_argument("--output", type=Path, required=True)
        if name == "distributions":
            command.add_argument("--asset-directory", type=Path, required=True)
        if name in ("seal", "verify"):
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
        elif args.command == "metadata":
            documents = generated_metadata(args.root, args.tag)
            output = args.output.resolve()
            if output == args.root.resolve():
                raise ValueError("generated metadata must not overwrite the source templates")
            output.mkdir(parents=True, exist_ok=True)
            for name, document in documents.items():
                target = output / name
                if target.is_symlink():
                    raise ValueError("generated metadata output must not follow symlinks")
                target.write_text(
                    json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8"
                )
            result = {"python": python_version(args.tag), "metadata": sorted(documents)}
        elif args.command == "distributions":
            result = distribution_versions(args.root, args.asset_directory, args.tag)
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
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        SyntaxError,
        tarfile.TarError,
        zipfile.BadZipFile,
        subprocess.TimeoutExpired,
    ) as error:
        parser.exit(1, f"release input verification failed: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
