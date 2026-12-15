#!/usr/bin/env python3
"""Qualify the actual default server inside the isolated built Docker image."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import time
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def verify_sources(root: Path) -> dict:
    manifest = json.loads((root / "deployment-manifest.json").read_text())
    require(manifest["working_tree_dirty"] is False, "container source is not a committed snapshot")
    expected = {"deployment-manifest.json"}
    for row in manifest["files"]:
        name = row["path"]
        path = PurePosixPath(name)
        require(
            isinstance(name, str)
            and not path.is_absolute()
            and name == path.as_posix()
            and not any(part in {".", ".."} for part in path.parts)
            and name not in expected,
            "unsafe or duplicate source manifest path",
        )
        expected.add(name)
        source = root / name
        require(source.is_file() and not source.is_symlink(), "missing or symlinked image source")
        data = source.read_bytes()
        require(len(data) == row["bytes"], "image source size changed")
        require(
            "sha256:" + hashlib.sha256(data).hexdigest() == row["sha256"],
            "image source bytes differ from the prepared snapshot",
        )
    actual = set()
    for path in root.rglob("*"):
        require(not path.is_symlink(), "image source inventory contains a symlink")
        if path.is_file():
            actual.add(path.relative_to(root).as_posix())
    require(actual == expected, "image contains missing or unreviewed source files")
    return manifest


def verify_dependencies(root: Path) -> dict[str, str]:
    from packaging.requirements import Requirement

    def normalize(name: str) -> str:
        return re.sub(r"[-_.]+", "-", name).lower()

    expected = {}
    for line in (root / "runtime-requirements.txt").read_text().splitlines():
        line = line.strip().removesuffix("\\").strip()
        if not line or line.startswith(("#", "--hash=")):
            continue
        requirement = Requirement(line)
        if requirement.marker and not requirement.marker.evaluate():
            continue
        versions = list(requirement.specifier)
        require(
            len(versions) == 1 and versions[0].operator == "==", "runtime version is not pinned"
        )
        expected[normalize(requirement.name)] = versions[0].version
    actual = {
        normalize(package.metadata["Name"]): package.version
        for package in importlib.metadata.distributions()
    }
    require(actual == expected, "installed image closure differs from audited pinned requirements")
    require("orjson" not in actual, "unsafe distribution is present in the image")
    return actual


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("container qualification output must be new")
    started = time.monotonic()
    result = {
        "schema_version": "openenv-container-qualification-v1",
        "passed": False,
        "evidence_level": "E2",
        "empirical_claim": False,
        "model_calls": 0,
        "public_deployment_performed": False,
        "publication_eligible": False,
    }
    try:
        require(os.getuid() == 1000, "qualified container must run as UID 1000")
        require(platform.machine() == "x86_64", "unqualified container architecture")
        require(platform.python_version() == "3.14.11", "unexpected pinned Python runtime")
        result["source"] = verify_sources(ROOT)
        result["packages"] = verify_dependencies(ROOT)
        from pelican_canvas_env import JSON_RUNTIME
        from verify_transport import exercise, http_probe

        result["json_runtime"] = JSON_RUNTIME
        deadline = time.monotonic() + 30
        while True:
            try:
                if http_probe(7860, "/health")[0] == 200:
                    break
            except (OSError, ValueError):
                pass
            require(time.monotonic() < deadline, "default container server readiness timed out")
            time.sleep(0.1)
        require(http_probe(7860, "/schema")[0] == 200, "container schema endpoint is unavailable")
        require(http_probe(7860, "/web")[0] == 404, "container exposed an unqualified UI")
        result.update(asyncio.run(asyncio.wait_for(exercise(7860), timeout=165)))
    except Exception as error:
        result["error_type"] = type(error).__name__
        result["error"] = str(error)[-2000:]
    result["elapsed_seconds"] = time.monotonic() - started
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"passed": result["passed"], "error": result.get("error")}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
