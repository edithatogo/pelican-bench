#!/usr/bin/env python3
"""Publish release assets without replacing any existing asset bytes.

Dry-run is the default. Existing assets must match exact SHA-256 and length;
unknown digests are verified through a bounded download before any write.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess  # nosec B404
import tempfile
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import quote

# The privileged publication job has no project dependencies installed. Load the
# reviewed standard-library helper directly, without package __init__/pydantic.
_IO_SPEC = importlib.util.spec_from_file_location(
    "release_io", Path(__file__).resolve().parents[1] / "src/pelicanbench/io.py"
)
if _IO_SPEC is None or _IO_SPEC.loader is None:
    raise RuntimeError("release I/O helper is unavailable")
_IO = importlib.util.module_from_spec(_IO_SPEC)
_IO_SPEC.loader.exec_module(_IO)
file_hash = _IO.file_hash
write_json = _IO.write_json

MAX_ASSETS = 256
MAX_ASSET_BYTES = 2 * 1024 * 1024 * 1024


class ReleaseClient(Protocol):
    def get_release(self, tag: str) -> dict[str, Any] | None: ...
    def list_assets(self, release_id: int) -> list[dict[str, Any]]: ...
    def asset_digest(self, asset: dict[str, Any], expected_size: int) -> str: ...
    def create_release(self, tag: str, files: list[Path]) -> None: ...
    def upload_assets(self, tag: str, files: list[Path]) -> None: ...


class GitHubReleaseClient:
    def __init__(self, repository: str) -> None:
        if re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository) is None:
            raise ValueError("repository must be an explicit owner/name")
        self.repository = repository

    def _call(self, arguments: list[str], *, allow_missing: bool = False) -> Any:
        result = subprocess.run(  # nosec B603, B607
            ["gh", *arguments], check=False, capture_output=True, text=True, timeout=300
        )
        if result.returncode:
            if allow_missing and "(HTTP 404)" in result.stderr:
                return None
            raise RuntimeError(f"GitHub release command failed: {result.stderr[-2000:]}")
        return json.loads(result.stdout) if result.stdout.strip() else None

    def get_release(self, tag: str) -> dict[str, Any] | None:
        return self._call(
            [
                "api",
                "--hostname",
                "github.com",
                f"repos/{self.repository}/releases/tags/{quote(tag, safe='')}",
            ],
            allow_missing=True,
        )

    def list_assets(self, release_id: int) -> list[dict[str, Any]]:
        rows = []
        for page in range(1, 5):
            batch = self._call(
                [
                    "api",
                    "--hostname",
                    "github.com",
                    f"repos/{self.repository}/releases/{release_id}/assets?per_page=100&page={page}",
                ]
            )
            if not isinstance(batch, list):
                raise ValueError("GitHub asset inventory is not an array")
            rows.extend(batch)
            if len(rows) > MAX_ASSETS:
                raise ValueError("remote release exceeds the asset inventory limit")
            if len(batch) < 100:
                return rows
        raise ValueError("remote asset pagination did not terminate")

    def asset_digest(self, asset: dict[str, Any], expected_size: int) -> str:
        digest = asset.get("digest")
        if isinstance(digest, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            return digest
        # Legacy assets without a server digest still need byte-level verification.
        # The GitHub CLI keeps the token out of command arguments and follows its
        # authenticated asset redirect; the file is never treated as executable.
        with tempfile.TemporaryFile() as output:
            subprocess.run(  # nosec B603, B607
                [
                    "gh",
                    "api",
                    "--hostname",
                    "github.com",
                    "-H",
                    "Accept: application/octet-stream",
                    f"repos/{self.repository}/releases/assets/{asset['id']}",
                ],
                stdout=output,
                stderr=subprocess.PIPE,
                check=True,
                timeout=300,
            )
            if output.tell() != expected_size:
                raise ValueError("downloaded release asset differs from its declared size")
            output.seek(0)
            value = hashlib.file_digest(output, "sha256").hexdigest()
        return "sha256:" + value

    def create_release(self, tag: str, files: list[Path]) -> None:
        self._mutation(
            [
                "release",
                "create",
                tag,
                *(str(path) for path in files),
                "--repo",
                f"github.com/{self.repository}",
                "--verify-tag",
                "--generate-notes",
            ]
        )

    def upload_assets(self, tag: str, files: list[Path]) -> None:
        # Absence of --clobber is deliberate: a concurrent same-name upload must fail.
        self._mutation(
            [
                "release",
                "upload",
                tag,
                *(str(path) for path in files),
                "--repo",
                f"github.com/{self.repository}",
            ]
        )

    @staticmethod
    def _mutation(arguments: list[str]) -> None:
        subprocess.run(["gh", *arguments], check=True, timeout=600)  # nosec B603, B607


def local_assets(files: list[Path]) -> list[dict[str, Any]]:
    if not files or len(files) > MAX_ASSETS:
        raise ValueError("release assets must be nonempty and bounded")
    names: set[str] = set()
    rows = []
    for path in sorted(files):
        if path.is_symlink() or not path.is_file():
            raise ValueError("release assets must be ordinary files")
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,254}", path.name) is None:
            raise ValueError("release asset basename is not safe for the GitHub CLI")
        if path.name.casefold() in names:
            raise ValueError(f"release asset basename collision: {path.name}")
        names.add(path.name.casefold())
        size = path.stat().st_size
        if size > MAX_ASSET_BYTES:
            raise ValueError("release asset exceeds the byte limit")
        rows.append(
            {
                "path": str(path.resolve()),
                "name": path.name,
                "size": size,
                "sha256": file_hash(path),
            }
        )
    return rows


def compare_assets(
    local: list[dict[str, Any]], remote: list[dict[str, Any]], client: ReleaseClient
) -> tuple[list[str], list[str]]:
    if len(remote) > MAX_ASSETS:
        raise ValueError("remote release exceeds the asset inventory limit")
    by_name = {}
    for asset in remote:
        if not isinstance(asset, dict):
            raise ValueError("remote release asset must be an object")
        name = asset.get("name")
        if not isinstance(name, str) or name.casefold() in by_name:
            raise ValueError("remote release has duplicate or invalid asset names")
        by_name[name.casefold()] = asset
    reused, missing = [], []
    for item in local:
        asset = by_name.get(item["name"].casefold())
        if asset is None:
            missing.append(item["name"])
            continue
        if (
            asset.get("name") != item["name"]
            or asset.get("state") != "uploaded"
            or type(asset.get("size")) is not int
            or asset["size"] != item["size"]
            or type(asset.get("id")) is not int
            or asset["id"] <= 0
            or client.asset_digest(asset, item["size"]) != item["sha256"]
        ):
            raise ValueError(f"existing release asset differs from prepared bytes: {item['name']}")
        reused.append(item["name"])
    return reused, missing


def publish_release(
    tag: str, files: list[Path], client: ReleaseClient, *, execute: bool = False
) -> dict[str, Any]:
    if re.fullmatch(r"v[A-Za-z0-9._/-]{1,127}", tag) is None:
        raise ValueError("release requires an explicit version tag")
    prepared = local_assets(files)  # Detect every local collision before remote access.
    release = client.get_release(tag)
    if release is not None and (
        not isinstance(release, dict)
        or release.get("tag_name") != tag
        or type(release.get("id")) is not int
        or release["id"] <= 0
    ):
        raise ValueError("remote release identity does not match the requested tag")
    remote = client.list_assets(release["id"]) if release is not None else []
    reused, missing = compare_assets(prepared, remote, client)
    result = {
        "schema_version": "immutable-release-publication-v1",
        "tag": tag,
        "status": "dry-run",
        "assets": prepared,
        "reused_assets": reused,
        "missing_assets": missing,
        "external_writes_executed": False,
    }
    if not execute:
        return result
    with tempfile.TemporaryDirectory(prefix="pelican-release-assets-") as directory:
        staged = []
        for item in prepared:
            target = Path(directory) / item["name"]
            shutil.copyfile(item["path"], target)
            if target.stat().st_size != item["size"] or file_hash(target) != item["sha256"]:
                raise ValueError("local release bytes changed after preflight")
            if item["name"] in missing:
                staged.append(target)
        if release is None:
            client.create_release(tag, staged)
        elif staged:
            client.upload_assets(tag, staged)
    observed = client.get_release(tag)
    if (
        not isinstance(observed, dict)
        or observed.get("tag_name") != tag
        or type(observed.get("id")) is not int
        or observed["id"] <= 0
        or (release is not None and observed.get("id") != release["id"])
    ):
        raise ValueError("published release identity changed or is unavailable")
    verified, absent = compare_assets(prepared, client.list_assets(observed["id"]), client)
    if absent:
        raise ValueError("published release is missing prepared assets")
    return result | {
        "status": "verified",
        "release_id": observed["id"],
        "verified_assets": verified,
        "uploaded_assets": missing,
        "missing_assets": [],
        "external_writes_executed": bool(missing),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--asset-directory", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    try:
        files = [
            path
            for directory in args.asset_directory
            for path in directory.iterdir()
            if path.is_file() or path.is_symlink()
        ]
        result = publish_release(
            args.tag, files, GitHubReleaseClient(args.repository), execute=args.execute
        )
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        write_json(
            args.output,
            {
                "schema_version": "immutable-release-publication-v1",
                "status": "failed",
                "tag": args.tag,
                "error_type": type(exc).__name__,
                "publication_verified": False,
                "external_write_state": "not-confirmed",
            },
        )
        raise
    write_json(args.output, result)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
