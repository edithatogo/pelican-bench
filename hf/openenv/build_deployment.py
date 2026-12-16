#!/usr/bin/env python3
"""Prepare an explicit Docker Space source snapshot without publishing it."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess  # nosec B404
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UV_VERSION = "0.13.15"
MAX_FILE_BYTES = 1024 * 1024
SOURCE_FILES = {
    "README.md": "hf/openenv/deployment/README.md",
    "Dockerfile": "hf/openenv/deployment/Dockerfile",
    "LICENSE": "LICENSE",
    "source-metadata/pelicanbench-pyproject.toml": "pyproject.toml",
    **{
        f"src/pelicanbench/{name}": f"src/pelicanbench/{name}"
        for name in (
            "__init__.py",
            "models.py",
            "io.py",
            "canvas.py",
            "environments.py",
            "optional_runtime.py",
            "py.typed",
        )
    },
    **{
        f"hf/openenv/{name}": f"hf/openenv/{name}"
        for name in (
            "app.py",
            "pyproject.toml",
            "uv.lock",
            "runtime-sources.json",
            "verify_transport.py",
            "verify_session_lifetimes.py",
            "verify_container.py",
            "deployment/container-pins.json",
        )
    },
    **{
        f"hf/openenv/pelican_canvas_env/{name}": f"hf/openenv/pelican_canvas_env/{name}"
        for name in (
            "__init__.py",
            "_json_runtime.py",
            "client.py",
            "environment.py",
            "models.py",
            "server.py",
            "py.typed",
        )
    },
}


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def read_source(root: Path, relative: str) -> bytes:
    path = root / relative
    for part in (path, *path.parents):
        if part.is_symlink():
            raise ValueError(f"source traverses a symlink: {relative}")
        if part == root:
            break
    if not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"missing or oversized deployment source: {relative}")
    payload = path.read_bytes()
    if len(payload) > MAX_FILE_BYTES:
        raise ValueError(f"deployment source exceeded its byte budget: {relative}")
    payload.decode("utf-8")
    return payload


def prepare_deployment(root: Path, *, allow_dirty: bool = False) -> dict[str, bytes]:
    root = root.absolute()

    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=root, text=True, timeout=10).strip()  # nosec B603, B607

    dirty = bool(git("status", "--porcelain=v1", "--untracked-files=all"))
    if dirty and (not allow_dirty or os.environ.get("GITHUB_ACTIONS") == "true"):
        raise ValueError("deployment snapshots require clean committed sources")
    payload = {target: read_source(root, source) for target, source in SOURCE_FILES.items()}
    uv = shutil.which("uv")
    if uv is None:
        raise ValueError("the pinned uv resolver is required")
    version = subprocess.check_output([uv, "--version"], text=True, timeout=10).strip()  # nosec B603
    if not (version == f"uv {UV_VERSION}" or version.startswith(f"uv {UV_VERSION} ")):
        raise ValueError(f"deployment preparation requires uv=={UV_VERSION}")
    command = [
        uv,
        "export",
        "--project",
        "hf/openenv",
        "--locked",
        "--no-dev",
        "--no-emit-project",
        "--no-emit-package",
        "pelicanbench",
        "--no-header",
        "--no-annotate",
        "--format",
        "requirements.txt",
    ]
    requirements = subprocess.check_output(command, cwd=root, timeout=60)  # nosec B603
    if not requirements or len(requirements) > MAX_FILE_BYTES:
        raise ValueError("exported runtime requirements exceeded their byte budget")
    if any(
        line.startswith((b"orjson==", b"-e ", b"--editable ")) for line in requirements.splitlines()
    ):
        raise ValueError("unsafe or editable distribution appeared in the runtime export")
    payload["runtime-requirements.txt"] = requirements
    files = [
        {
            "path": target,
            "source_path": SOURCE_FILES.get(target, "generated:locked-runtime-requirements"),
            "bytes": len(data),
            "sha256": digest(data),
        }
        for target, data in sorted(payload.items())
    ]
    manifest = {
        "schema_version": "openenv-deployment-source-v1",
        "source_commit": git("rev-parse", "HEAD"),
        "source_tree": git("rev-parse", "HEAD^{tree}"),
        "working_tree_dirty": dirty,
        "publication_kind": "development-snapshot",
        "publication_eligible": False,
        "evidence_level": "E2",
        "empirical_claim": False,
        "model_calls": 0,
        "required_hardware": "cpu-basic",
        "hardware_upgrade_authorized": False,
        "resolver": version,
        "source_scope": "Unmodified canonical Canvas/import modules and the optional transport; no scorer or model execution.",
        "runtime_installation": "Hash-locked third-party wheels plus the explicitly listed canonical source modules on PYTHONPATH; no editable project installation.",
        "files": files,
    }
    payload["deployment-manifest.json"] = (
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    ).encode()
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--allow-dirty", action="store_true", help="local unpublished inspection only"
    )
    args = parser.parse_args()
    payload = prepare_deployment(ROOT, allow_dirty=args.allow_dirty)
    args.output.mkdir(parents=True, exist_ok=False)
    for relative, data in payload.items():
        target = args.output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    print(json.dumps({"prepared_files": len(payload), "publication_performed": False}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
