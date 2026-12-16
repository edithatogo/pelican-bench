#!/usr/bin/env python3
"""Check the uv bootstrap closure or prepare an offline, review-required update.

The proposal contains a patch, never applies it, and never downloads or executes
the candidate. Supplied metadata hashes establish byte identity; independent
retrieval/review must establish that those bytes came from the named publishers.
"""

from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import json
import os
import re
import stat
from datetime import date
from operator import itemgetter
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlsplit

MAX_METADATA_BYTES = 2 * 1024 * 1024
MAX_SOURCE_BYTES = 4 * 1024 * 1024
MAX_WHEELS = 128
REQUIREMENTS = "tooling/uv-bootstrap-requirements.txt"
LOCK = "tooling/uv-bootstrap-lock.json"
BUILDER = "hf/openenv/build_deployment.py"
PINS = "hf/openenv/deployment/container-pins.json"
DOCKERFILES = ("envs/pelican-canvas-openenv/Dockerfile", "hf/openenv/deployment/Dockerfile")
MANAGED_PATHS = (REQUIREMENTS, LOCK, BUILDER, PINS, *DOCKERFILES)
STUDY_LOCK = "benchmark/protocol/v1-study-lock.json"
PROJECT_LOCKS = (
    "uv.lock",
    "hf/openenv/uv.lock",
    "hf/human-calibration/reference-v2-runtime/uv.lock",
)
SHA256 = re.compile(r"sha256:[0-9a-f]{64}")
VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
RESOLVER_LINE = re.compile(
    r"^FROM --platform=linux/amd64 ghcr\.io/astral-sh/uv:([0-9.]+)"
    r"@sha256:[0-9a-f]{64} AS resolver$",
    re.MULTILINE,
)


class BootstrapError(ValueError):
    """An input cannot safely become a bootstrap proposal or accepted closure."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise BootstrapError(message)


def sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def no_symlinks(path: Path) -> Path:
    require(".." not in path.parts, "path traversal is not allowed")
    absolute = path.absolute()
    require(not any(p.is_symlink() for p in (absolute, *absolute.parents)), "symlink path refused")
    return absolute


def read_bytes(path: Path, maximum: int = MAX_METADATA_BYTES) -> bytes:
    path = no_symlinks(path)
    try:
        before = path.stat(follow_symlinks=False)
        require(
            stat.S_ISREG(before.st_mode) and before.st_size <= maximum,
            "input is not a bounded regular file",
        )
        descriptor = os.open(
            path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        )
        with os.fdopen(descriptor, "rb") as handle:
            actual = os.fstat(handle.fileno())
            require(
                (actual.st_dev, actual.st_ino) == (before.st_dev, before.st_ino),
                "input changed while opening",
            )
            data = handle.read(maximum + 1)
        require(len(data) <= maximum, "input exceeds its byte budget")
        return data
    except OSError as error:
        raise BootstrapError("input is unavailable") from error


def json_object(data: bytes) -> dict[str, Any]:
    require(len(data) <= MAX_METADATA_BYTES, "metadata exceeds its byte budget")

    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        value: dict[str, Any] = {}
        for key, item in pairs:
            require(key not in value, "duplicate JSON key")
            value[key] = item
        return value

    def invalid_constant(_value: str) -> None:
        raise BootstrapError("nonfinite JSON constant")

    try:
        value = json.loads(data, object_pairs_hook=unique, parse_constant=invalid_constant)
    except (ValueError, UnicodeError, RecursionError) as error:
        raise BootstrapError("invalid JSON metadata") from error
    require(isinstance(value, dict), "metadata must be an object")
    return value


def stable_version(value: Any) -> str:
    require(
        isinstance(value, str) and len(value) <= 32 and VERSION.fullmatch(value) is not None,
        "version must be a stable three-part release",
    )
    require(
        tuple(map(int, value.split("."))) >= (0, 13, 4),
        "version predates the bootstrap advisory fix",
    )
    return value


def observed_date(value: Any) -> str:
    try:
        require(
            isinstance(value, str) and date.fromisoformat(value).isoformat() == value,
            "observation date must use YYYY-MM-DD",
        )
    except ValueError as error:
        raise BootstrapError("invalid observation date") from error
    return value


def is_digest(value: Any) -> bool:
    return isinstance(value, str) and SHA256.fullmatch(value) is not None


def positive_size(value: Any, maximum: int = 128 * 1024 * 1024) -> bool:
    return type(value) is int and 0 < value <= maximum


def wheel_inventory(rows: Any, version: str) -> list[dict[str, Any]]:
    require(
        isinstance(rows, list) and 0 < len(rows) <= MAX_WHEELS + 1, "invalid release file inventory"
    )
    wheels: list[dict[str, Any]] = []
    names: set[str] = set()
    hashes: set[str] = set()
    for row in rows:
        require(isinstance(row, dict), "invalid release file")
        if row.get("packagetype") == "sdist":
            continue
        require(row.get("packagetype") == "bdist_wheel", "unknown distribution type")
        name = row.get("filename")
        require(
            isinstance(name, str)
            and len(name) <= 200
            and re.fullmatch(
                rf"uv-{re.escape(version)}-[A-Za-z0-9_.]+-[A-Za-z0-9_.]+-[A-Za-z0-9_.]+\.whl", name
            )
            is not None,
            "wheel filename/version disagrees",
        )
        require(row.get("yanked") is False, "yanked or unknown wheel status")
        raw_hashes = row.get("digests")
        require(isinstance(raw_hashes, dict), "missing wheel digest")
        digest = raw_hashes.get("sha256")
        require(isinstance(digest, str) and is_digest("sha256:" + digest), "invalid wheel SHA-256")
        require(name not in names and digest not in hashes, "duplicate wheel identity")
        names.add(name)
        hashes.add(digest)
        require(positive_size(row.get("size")), "invalid wheel size")
        url = row.get("url")
        require(isinstance(url, str) and len(url) <= 1024, "invalid wheel URL")
        try:
            parts = urlsplit(url)
            require(
                parts.scheme == "https"
                and parts.netloc == "files.pythonhosted.org"
                and not parts.query
                and not parts.fragment
                and re.fullmatch(r"/packages/[A-Za-z0-9_./-]+", parts.path) is not None
                and PurePosixPath(parts.path).name == name
                and ".." not in PurePosixPath(parts.path).parts,
                "wheel URL does not identify the expected publisher file",
            )
        except ValueError as error:
            raise BootstrapError("invalid wheel URL") from error
        wheels.append({"filename": name, "sha256": digest, "size": row["size"], "url": url})
    require(0 < len(wheels) <= MAX_WHEELS, "no bounded wheel-only closure")
    return sorted(wheels, key=itemgetter("filename"))


def build_lock(
    pypi_bytes: bytes,
    manifest_bytes: bytes,
    config_bytes: bytes,
    version: str,
    captured_date: str,
    manifest_digest: str,
) -> dict[str, Any]:
    version = stable_version(version)
    captured_date = observed_date(captured_date)
    require(
        all(
            len(value) <= MAX_METADATA_BYTES for value in (pypi_bytes, manifest_bytes, config_bytes)
        ),
        "metadata exceeds its byte budget",
    )
    require(
        is_digest(manifest_digest) and sha256(manifest_bytes) == manifest_digest,
        "OCI manifest digest does not match supplied bytes",
    )
    pypi = json_object(pypi_bytes)
    info = pypi.get("info")
    require(
        isinstance(info, dict) and info.get("name") == "uv" and info.get("version") == version,
        "PyPI project/version disagrees",
    )
    require(
        "requires_dist" in info and info["requires_dist"] in (None, []),
        "uv no-dependencies policy changed or is unobserved",
    )
    wheels = wheel_inventory(pypi.get("urls"), version)
    manifest, config = json_object(manifest_bytes), json_object(config_bytes)
    require(
        type(manifest.get("schemaVersion")) is int
        and manifest["schemaVersion"] == 2
        and manifest.get("mediaType")
        in (
            "application/vnd.oci.image.manifest.v1+json",
            "application/vnd.docker.distribution.manifest.v2+json",
        ),
        "expected an image manifest, not a tag index",
    )
    descriptor = manifest.get("config")
    require(
        isinstance(descriptor, dict)
        and descriptor.get("mediaType")
        in (
            "application/vnd.oci.image.config.v1+json",
            "application/vnd.docker.container.image.v1+json",
        )
        and descriptor.get("digest") == sha256(config_bytes)
        and positive_size(descriptor.get("size"))
        and descriptor["size"] == len(config_bytes),
        "OCI configuration descriptor does not match supplied bytes",
    )
    require(
        config.get("os") == "linux" and config.get("architecture") == "amd64",
        "resolver image must identify linux/amd64",
    )
    image_config = config.get("config")
    labels = image_config.get("Labels") if isinstance(image_config, dict) else None
    require(
        isinstance(labels, dict)
        and labels.get("org.opencontainers.image.version") == version
        and labels.get("org.opencontainers.image.source") == "https://github.com/astral-sh/uv",
        "resolver image version/source labels disagree",
    )
    layers = manifest.get("layers")
    require(isinstance(layers, list) and 0 < len(layers) <= 128, "invalid image layer inventory")
    layer_hashes = []
    for layer in layers:
        require(
            isinstance(layer, dict)
            and is_digest(layer.get("digest"))
            and positive_size(layer.get("size"), 2 * 1024 * 1024 * 1024),
            "invalid image layer descriptor",
        )
        layer_hashes.append(layer["digest"])
    require(len(set(layer_hashes)) == len(layer_hashes), "duplicate image layer digest")
    return {
        "schema_version": "uv-bootstrap-lock-v1",
        "version": version,
        "observed_date": captured_date,
        "metadata": {
            "pypi_url": f"https://pypi.org/pypi/uv/{version}/json",
            "pypi_sha256": sha256(pypi_bytes),
            "manifest_url": f"https://ghcr.io/v2/astral-sh/uv/manifests/{manifest_digest}",
            "config_url": f"https://ghcr.io/v2/astral-sh/uv/blobs/{sha256(config_bytes)}",
        },
        "wheels": wheels,
        "resolver": {
            "registry": "ghcr.io",
            "repository": "astral-sh/uv",
            "platform": "linux/amd64",
            "tag_at_pin": version,
            "manifest_digest": manifest_digest,
            "config_digest": sha256(config_bytes),
            "layer_digests": layer_hashes,
            "observed_date": captured_date,
            "verification": "Supplied manifest/configuration bytes matched SHA-256 descriptors and linux/amd64; publisher origin requires independent retrieval review.",
        },
    }


def validate_lock(lock: dict[str, Any]) -> dict[str, Any]:
    require(lock.get("schema_version") == "uv-bootstrap-lock-v1", "unknown bootstrap lock schema")
    version = stable_version(lock.get("version"))
    captured_date = observed_date(lock.get("observed_date"))
    rows = lock.get("wheels")
    require(
        isinstance(rows, list) and all(isinstance(row, dict) for row in rows),
        "missing locked wheels",
    )
    checked = wheel_inventory(
        [
            {
                "filename": row.get("filename"),
                "digests": {"sha256": row.get("sha256")},
                "size": row.get("size"),
                "url": row.get("url"),
                "packagetype": "bdist_wheel",
                "yanked": False,
            }
            for row in rows
        ],
        version,
    )
    require(checked == rows, "locked wheel inventory is not canonical")
    image = lock.get("resolver")
    require(
        isinstance(image, dict)
        and image.get("registry") == "ghcr.io"
        and image.get("repository") == "astral-sh/uv"
        and image.get("platform") == "linux/amd64"
        and image.get("tag_at_pin") == version
        and image.get("observed_date") == captured_date
        and is_digest(image.get("manifest_digest"))
        and is_digest(image.get("config_digest")),
        "resolver lock identity disagrees",
    )
    layers = image.get("layer_digests")
    require(
        isinstance(layers, list)
        and 0 < len(layers) <= 128
        and all(is_digest(value) for value in layers)
        and len(set(layers)) == len(layers),
        "invalid locked layer inventory",
    )
    metadata = lock.get("metadata")
    require(
        isinstance(metadata, dict)
        and is_digest(metadata.get("pypi_sha256"))
        and metadata.get("pypi_url") == f"https://pypi.org/pypi/uv/{version}/json"
        and metadata.get("manifest_url")
        == f"https://ghcr.io/v2/astral-sh/uv/manifests/{image['manifest_digest']}"
        and metadata.get("config_url")
        == f"https://ghcr.io/v2/astral-sh/uv/blobs/{image['config_digest']}",
        "metadata source binding disagrees",
    )
    return lock


def render_requirements(lock: dict[str, Any]) -> str:
    lines = [
        "# uv bootstrap only: no source distributions or dependencies.",
        f"# Metadata: {lock['metadata']['pypi_url']} (captured {lock['observed_date']}).",
        "# Wheel inventory: tooling/uv-bootstrap-lock.json; changes require independent review.",
        "# Install with --require-hashes --only-binary=:all: --no-deps.",
        f"uv=={lock['version']}",
    ]
    lines[-1] += " \\\n" + " \\\n".join(
        "    --hash=sha256:" + row["sha256"] for row in lock["wheels"]
    )
    return "\n".join(lines) + "\n"


def resolver_from(lock: dict[str, Any]) -> str:
    return f"FROM --platform=linux/amd64 ghcr.io/astral-sh/uv:{lock['version']}@{lock['resolver']['manifest_digest']} AS resolver"


def requirement_identity(text: str) -> tuple[str, list[str]]:
    body = " ".join(
        line.strip().removesuffix("\\").strip()
        for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    )
    match = re.fullmatch(r"uv==([0-9.]+)((?:\s+--hash=sha256:[0-9a-f]{64})+)", body)
    require(match is not None, "bootstrap requirements contain unsupported input")
    version = stable_version(match[1])
    hashes = re.findall(r"--hash=sha256:([0-9a-f]{64})", match[2])
    require(
        0 < len(hashes) <= MAX_WHEELS and len(set(hashes)) == len(hashes),
        "invalid requirement hashes",
    )
    return version, hashes


def builder_version(text: str) -> str:
    try:
        tree = ast.parse(text)
        assignments = [
            node
            for node in tree.body
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "UV_VERSION"
                for target in node.targets
            )
        ]
        require(len(assignments) == 1, "deployment resolver needs one literal version guard")
        version = ast.literal_eval(assignments[0].value)
    except (SyntaxError, ValueError, TypeError, RecursionError) as error:
        raise BootstrapError("invalid deployment version guard") from error
    require(text.count(f'UV_VERSION = "{version}"') == 1, "deployment version declaration changed")
    return stable_version(version)


def source_text(root: Path, name: str) -> str:
    try:
        return read_bytes(root / name, MAX_SOURCE_BYTES).decode("utf-8")
    except UnicodeError as error:
        raise BootstrapError("source is not UTF-8") from error


def preserved_sources(root: Path) -> dict[str, str]:
    protocol = json_object(read_bytes(root / STUDY_LOCK))
    files = protocol.get("files")
    require(isinstance(files, list) and 0 < len(files) <= 256, "invalid frozen source inventory")
    preserved = {STUDY_LOCK: sha256(read_bytes(root / STUDY_LOCK))}
    for row in files:
        require(
            isinstance(row, dict) and isinstance(row.get("path"), str), "invalid frozen source path"
        )
        name = row["path"]
        path = PurePosixPath(name)
        require(
            name == path.as_posix()
            and not path.is_absolute()
            and ".." not in path.parts
            and name not in preserved
            and name not in MANAGED_PATHS,
            "unsafe or coupled frozen source path",
        )
        actual = sha256(read_bytes(root / name, MAX_SOURCE_BYTES))
        require(actual == row.get("sha256"), "frozen source bytes changed")
        preserved[name] = actual
    for name in PROJECT_LOCKS:
        preserved[name] = sha256(read_bytes(root / name, MAX_SOURCE_BYTES))
    return preserved


def current_sources(root: Path) -> dict[str, str]:
    no_symlinks(root)
    return {
        name: source_text(root, name)
        for name in MANAGED_PATHS
        if name != LOCK or (root / name).exists() or (root / name).is_symlink()
    }


def resolver_record(pins: dict[str, Any]) -> dict[str, Any]:
    require(
        pins.get("schema_version") == "openenv-container-pins-v1", "unknown container pins schema"
    )
    images = pins.get("images")
    require(
        isinstance(images, list)
        and 0 < len(images) <= 8
        and all(isinstance(row, dict) for row in images),
        "invalid container pin inventory",
    )
    found = [image for image in images if image.get("repository") == "astral-sh/uv"]
    require(
        len(found) == 1 and found[0].get("registry") == "ghcr.io", "ambiguous resolver image record"
    )
    return found[0]


def validate_current(root: Path) -> dict[str, Any]:
    sources = current_sources(root)
    require(LOCK in sources, "reviewed bootstrap source lock is missing")
    lock = validate_lock(json_object(sources[LOCK].encode()))
    version, hashes = requirement_identity(sources[REQUIREMENTS])
    require(
        version == lock["version"] and hashes == [row["sha256"] for row in lock["wheels"]],
        "requirements differ from locked wheel metadata",
    )
    require(builder_version(sources[BUILDER]) == version, "deployment guard differs from bootstrap")
    for name in DOCKERFILES:
        matches = RESOLVER_LINE.findall(sources[name])
        require(
            matches == [version] and resolver_from(lock) in sources[name].splitlines(),
            "resolver Dockerfile differs from bootstrap lock",
        )
    record = resolver_record(json_object(sources[PINS].encode()))
    for key, value in lock["resolver"].items():
        if key != "verification":
            require(record.get(key) == value, "container metadata differs from bootstrap lock")
    preserved_sources(root)
    return lock


def prepare_proposal(root: Path, lock: dict[str, Any]) -> tuple[dict[str, Any], str]:
    validate_lock(lock)
    before = current_sources(root)
    preserved = preserved_sources(root)
    current = (
        validate_lock(json_object(before[LOCK].encode()))["version"]
        if LOCK in before
        else requirement_identity(before[REQUIREMENTS])[0]
    )
    allowed_versions = {current, lock["version"]}
    require(
        requirement_identity(before[REQUIREMENTS])[0] in allowed_versions,
        "unexpected partial requirement version",
    )
    old_builder = builder_version(before[BUILDER])
    require(old_builder in allowed_versions, "unexpected partial deployment version")
    after = dict(before)
    after[REQUIREMENTS] = render_requirements(lock)
    after[LOCK] = json.dumps(lock, indent=2, sort_keys=True) + "\n"
    after[BUILDER] = before[BUILDER].replace(
        f'UV_VERSION = "{old_builder}"', f'UV_VERSION = "{lock["version"]}"'
    )
    pins = json_object(before[PINS].encode())
    old_image = resolver_record(pins)
    require(old_image.get("tag_at_pin") in allowed_versions, "unexpected partial container version")
    if any(
        old_image.get(key) != value
        for key, value in lock["resolver"].items()
        if key != "verification"
    ):
        old_image.clear()
        old_image.update(lock["resolver"])
        pins["observed_date"] = lock["observed_date"]
        after[PINS] = json.dumps(pins, indent=2, sort_keys=True) + "\n"
    for name in DOCKERFILES:
        versions = RESOLVER_LINE.findall(before[name])
        require(
            len(versions) == 1 and versions[0] in allowed_versions,
            "unexpected partial resolver FROM",
        )
        after[name] = RESOLVER_LINE.sub(resolver_from(lock), before[name])
    changes = {}
    patch = ""
    for name in MANAGED_PATHS:
        original, replacement = before.get(name, ""), after[name]
        if original != replacement:
            changes[name] = {
                "before_sha256": sha256(original.encode()) if name in before else None,
                "after_sha256": sha256(replacement.encode()),
            }
            patch += "".join(
                difflib.unified_diff(
                    original.splitlines(keepends=True),
                    replacement.splitlines(keepends=True),
                    fromfile=f"a/{name}" if name in before else "/dev/null",
                    tofile=f"b/{name}",
                )
            )
    report = {
        "schema_version": "uv-bootstrap-proposal-v1",
        "previous_version": current,
        "candidate_version": lock["version"],
        "review_status": "required",
        "network_observation_performed": False,
        "publisher_origin_verified": False,
        "candidate_executed": False,
        "repository_modified": False,
        "source_sha256": {name: sha256(text.encode()) for name, text in sorted(before.items())},
        "candidate_lock_sha256": sha256(after[LOCK].encode()),
        "preserved_sha256": preserved,
        "changes": changes,
        "patch_sha256": sha256(patch.encode()),
        "required_follow_up": [
            "independent publisher metadata retrieval/review",
            "apply and review the complete patch",
            "bootstrap contract and full harness",
            "actual container and protected receiving checks",
        ],
    }
    return report, patch


def write_proposal(output: Path, root: Path, report: dict[str, Any], patch: str) -> None:
    output = no_symlinks(output)
    require(
        not output.is_relative_to(root.absolute()), "proposal output must be outside the repository"
    )
    require(
        not output.exists() and output.parent.is_dir(),
        "proposal output must be a new directory in an existing parent",
    )
    try:
        output.mkdir(mode=0o700)
        (output / "update.patch").write_text(patch, encoding="utf-8")
        (output / "proposal.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    except OSError as error:
        raise BootstrapError("could not retain the complete proposal") from error


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--version")
    parser.add_argument("--observed-date")
    parser.add_argument("--pypi-json", type=Path)
    parser.add_argument("--manifest-json", type=Path)
    parser.add_argument("--config-json", type=Path)
    parser.add_argument("--manifest-digest")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    candidate_args = [
        args.version,
        args.observed_date,
        args.pypi_json,
        args.manifest_json,
        args.config_json,
        args.manifest_digest,
        args.output,
    ]
    if args.check and any(value is not None for value in candidate_args):
        parser.error("--check cannot be combined with proposal inputs")
    if not args.check and any(value is None for value in candidate_args):
        parser.error(
            "a proposal requires version, observed date, three metadata files, manifest digest and output"
        )
    try:
        if args.check:
            lock = validate_current(args.root)
            print(
                json.dumps(
                    {
                        "status": "consistent",
                        "version": lock["version"],
                        "network_observation_performed": False,
                    }
                )
            )
        else:
            lock = build_lock(
                read_bytes(args.pypi_json),
                read_bytes(args.manifest_json),
                read_bytes(args.config_json),
                args.version,
                args.observed_date,
                args.manifest_digest,
            )
            report, patch = prepare_proposal(args.root, lock)
            write_proposal(args.output, args.root, report, patch)
            print(
                json.dumps(
                    {
                        "status": "proposal_only",
                        "version": lock["version"],
                        "changed_files": len(report["changes"]),
                    }
                )
            )
    except BootstrapError as error:
        print(json.dumps({"status": "rejected", "reason": str(error)}))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
