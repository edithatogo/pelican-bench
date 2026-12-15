#!/usr/bin/env python3
"""Create the complete PelicanBench release package and QA receipt."""

from __future__ import annotations

import argparse
import re
from pathlib import Path, PurePosixPath

from pelicanbench.io import file_hash
from pelicanbench.release_packaging import build_release_package, create_deterministic_zip

ROOT = Path(__file__).resolve().parents[1]


def validate_version(version: str) -> None:
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", version) is None:
        raise ValueError("release version must be a safe single path component")


def verified_package_files(directory: Path) -> list[Path]:
    manifest = directory / "SHA256SUMS"
    if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size > 1024 * 1024:
        raise ValueError("complete package must contain its bounded regular checksum manifest")
    expected = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if match is None:
            raise ValueError("checksum manifest contains a malformed entry")
        digest, name = match.groups()
        relative = PurePosixPath(name)
        if (
            not relative.parts
            or relative.is_absolute()
            or ".." in relative.parts
            or name != relative.as_posix()
            or "\\" in name
            or any(ord(char) < 32 or ord(char) == 127 for char in name)
            or name == "SHA256SUMS"
            or name in expected
        ):
            raise ValueError("checksum manifest contains a duplicate or unsafe path")
        expected[name] = "sha256:" + digest
        if len(expected) > 10_000:
            raise ValueError("checksum manifest exceeds the file count limit")
    if not expected:
        raise ValueError("checksum manifest must cover a nonempty package")
    actual = {}
    for path in directory.rglob("*"):
        if path.is_symlink() or (not path.is_file() and not path.is_dir()):
            raise ValueError("complete package paths must be regular files or directories")
        if path.is_file() and path != manifest:
            actual[path.relative_to(directory).as_posix()] = path
    if set(actual) != set(expected):
        raise ValueError("checksum manifest does not match the complete package inventory")
    for name, path in actual.items():
        if file_hash(path) != expected[name]:
            raise ValueError(f"complete package checksum mismatch: {name}")
    return [manifest, *actual.values()]


def build_complete_archive(directory: Path, destination: Path, version: str) -> Path:
    """Preserve the complete package's nested paths and existing checksum manifest."""
    validate_version(version)
    directory = directory.resolve()
    if destination.resolve().is_relative_to(directory.resolve()):
        raise ValueError("complete archive must be outside the package directory")
    paths = verified_package_files(directory)
    return create_deterministic_zip(
        directory, destination, paths, prefix=f"pelican-bench-{version}-complete-release"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--profile", default="v0.4-alpha")
    parser.add_argument(
        "--clean-clone-receipt",
        type=Path,
        default=Path("artifacts/clean-clone-receipt.json"),
    )
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--complete-archive", type=Path)
    args = parser.parse_args()
    validate_version(args.version)
    receipt = build_release_package(
        ROOT,
        args.output,
        version=args.version,
        tag=args.tag,
        profile=args.profile,
        clean_clone_receipt=args.clean_clone_receipt,
        overwrite=args.overwrite,
    )
    print(args.output)
    print(receipt.package_hash)
    if args.complete_archive is not None:
        print(build_complete_archive(args.output, args.complete_archive, args.version))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
