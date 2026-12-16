#!/usr/bin/env python3
"""Opt-in serial feedback for four public SVG/canvas test files; never a CI gate."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import subprocess  # nosec B404
import sys
import time
from pathlib import Path
from typing import Any

TARGETS = (
    "tests/test_svg_scoring.py",
    "tests/test_metamorphic.py",
    "tests/unit/test_svg_namespace_audit.py",
    "tests/unit/test_canvas_atomicity.py",
)
PROFILE = "scripts/local_test_feedback.py"
ENVIRONMENT_KEYS = {
    "SOURCE_DATE_EPOCH",
    "HYPOTHESIS_PROFILE",
    "PB_CAIRO_LIBRARY_DIR",
    "PB_EXPECTED_CAIRO_VERSION",
    "LANG",
    "LC_ALL",
    "LC_CTYPE",
    "TZ",
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
}


def environment_inputs(environment: dict[str, str]) -> dict[str, str]:
    return {
        name: value
        for name, value in environment.items()
        if name in ENVIRONMENT_KEYS or name.startswith(("PYTHON", "LD_", "DYLD_"))
    }


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def json_digest(value: object) -> str:
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def cache_binding(files: dict[str, str], context: dict[str, Any]) -> str:
    # Python bodies are testmon's dependency boundary. File inventory and inputs
    # that testmon cannot trace must instead invalidate its entire local map.
    resources = {
        name: sha
        for name, sha in files.items()
        if not name.endswith(".py")
        or Path(name).name == "conftest.py"
        or name == PROFILE
        or sha == "missing-or-gitlink"
    }
    return json_digest({"schema": 1, "files": sorted(files), "resources": resources, **context})


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(  # nosec B603 B607
        ["git", *args], cwd=root, text=True, timeout=20
    )


def snapshot(root: Path) -> dict[str, str]:
    files = {}
    for name in git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split(
        "\0"
    ):
        if not name:
            continue
        path = root / name
        if path.is_symlink():
            raise ValueError(f"feedback profile does not admit symlink inputs: {name}")
        files[name] = digest(path.read_bytes()) if path.is_file() else "missing-or-gitlink"
    return files


def cache_matches(state: Path, database: Path, binding: str) -> bool:
    try:
        value = json.loads(state.read_text())
        return value == {"binding": binding, "database": digest(database.read_bytes())}
    except (OSError, ValueError):
        return False


class Counts:
    """Observe pytest hooks; do not infer a full inventory from testmon's cache."""

    def __init__(self, mode: str = "baseline") -> None:
        self.mode = mode
        self.collected = 0
        self.deselected = 0
        self.selected = 0
        self.executed: list[dict[str, str]] = []
        self.outcomes: dict[str, int] = {}
        self.selection_enabled = False
        self.dependency_collection_enabled = False

    def pytest_sessionstart(self, session: Any) -> None:
        if self.mode == "baseline":
            return
        import pytest

        config = session.config.testmon_config
        self.selection_enabled = bool(config.select)
        self.dependency_collection_enabled = bool(config.collect)
        if config.tmnet or not config.collect or config.select != (self.mode == "select"):
            raise pytest.UsageError("testmon did not enable the requested local feedback mode")

    def pytest_itemcollected(self, item: Any) -> None:
        self.collected += 1

    def pytest_deselected(self, items: list[Any]) -> None:
        self.deselected += len(items)

    def pytest_collection_finish(self, session: Any) -> None:
        self.selected = len(session.items)

    def pytest_runtest_logreport(self, report: Any) -> None:
        key = f"{report.when}:{report.outcome}"
        self.outcomes[key] = self.outcomes.get(key, 0) + 1
        if report.when == "call":
            self.executed.append(
                {
                    "nodeid_excerpt": report.nodeid[:240],
                    "nodeid_sha256": digest(report.nodeid.encode()),
                }
            )

    def outcome(self, returncode: int, mode: str) -> str:
        if returncode or any(key.endswith(":failed") for key in self.outcomes):
            return "failed"
        if not self.executed:
            return "no-changed-tests" if mode == "select" and not self.selected else "failed"
        return "selected-tests-passed" if mode == "select" else "profile-passed"


def main() -> int:
    started = time.perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("baseline", "rebuild", "select"), default="select")
    parser.add_argument("--output", type=Path, required=True, help="fresh local JSON receipt")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if Path.cwd().resolve() != root:
        parser.error("run this profile from the repository root")
    if args.output.exists():
        parser.error("output already exists; retain prior receipts and use a fresh path")
    for name, value in os.environ.items():
        if value and (
            name.startswith(("COVERAGE_", "TESTMON_", "TMNET_"))
            or name in {"PYTEST_ADDOPTS", "PYTEST_PLUGINS"}
        ):
            parser.error(f"unset {name}; this profile owns its local tracing and pytest options")
    if sys.gettrace() is not None:
        parser.error("run outside a debugger or coverage tracer")
    if importlib.metadata.version("pytest-testmon") != "2.4.2":
        parser.error("install the locked dev extra and feedback group first")

    cache = root / ".pytest_cache" / "pelican-feedback"
    if cache.resolve() != cache:
        parser.error("feedback cache must not be a symlink")
    cache.mkdir(parents=True, exist_ok=True)
    lock = cache / "running"
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        parser.error(
            "feedback is already running; inspect any interrupted process before clearing its lock"
        )

    try:
        files = snapshot(root)
        import cairocffi

        context = {
            "revision": git(root, "rev-parse", "HEAD").strip(),
            "tags": git(root, "for-each-ref", "--format=%(refname):%(objectname)", "refs/tags"),
            "python": sys.version,
            "interpreter": sys.executable,
            "packages": {
                item.metadata["Name"]: item.version for item in importlib.metadata.distributions()
            },
            "environment": json_digest(environment_inputs(dict(os.environ))),
            "cairo_version": cairocffi.cairo_version_string(),
            "targets": TARGETS,
        }
        binding = cache_binding(files, context)
        database, state = cache / ".testmondata", cache / "state.json"
        reusable = cache_matches(state, database, binding)
        mode = args.mode
        if mode == "select" and not reusable:
            mode = "rebuild"
        # Even an ordinary baseline failure must invalidate earlier selection.
        # Remove trust before running so exceptions/termination also fail closed.
        state.unlink(missing_ok=True)
        if mode == "rebuild":
            for path in cache.glob(".testmondata*"):
                if path.is_symlink() or not path.is_file():
                    raise ValueError("unexpected feedback cache entry")
                path.unlink()
        os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        os.environ["TESTMON_DATAFILE"] = str(database)
        import pytest

        command = [
            "-q",
            "-ra",
            "--strict-config",
            "--strict-markers",
            "-o",
            "addopts=",
            "-p",
            "_hypothesis_pytestplugin",
            "-p",
            "pytest_timeout",
            "--timeout=60",
            "-c",
            str(root / "pyproject.toml"),
            *[str(root / name) for name in TARGETS],
        ]
        if mode != "baseline":
            command.extend(
                [
                    "-p",
                    "testmon.pytest_testmon",
                    "--testmon-noselect" if mode == "rebuild" else "--testmon",
                ]
            )
        counts = Counts(mode)
        test_started = time.perf_counter()
        returncode = int(pytest.main(command, plugins=[counts]))
        test_seconds = time.perf_counter() - test_started
        source_unchanged = files == snapshot(root)
        outcome = counts.outcome(returncode, mode)
        if not source_unchanged:
            outcome, returncode = "failed-source-changed", 1
        elif outcome == "failed" and returncode == 0:
            returncode = 1
        payload = {
            "schema_version": 1,
            "scope": "local-feedback-only",
            # B105's password-name heuristic matches this boolean evidence flag.
            "full_suite_pass": False,  # nosec B105
            "requested_mode": args.mode,
            "actual_mode": mode,
            "outcome": outcome,
            "returncode": returncode,
            "source_unchanged": source_unchanged,
            "source_sha256": json_digest(files),
            "cache_binding": binding,
            "context": context,
            "counts": vars(counts),
            "pytest_seconds": test_seconds,
            "profile_seconds": time.perf_counter() - started,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x") as stream:
            json.dump(payload, stream, indent=2, sort_keys=True)
            stream.write("\n")
        if returncode == 0 and (mode != "baseline" or reusable):
            state.write_text(
                json.dumps({"binding": binding, "database": digest(database.read_bytes())})
            )
        print(f"Local feedback: {outcome}; {len(counts.executed)} executed; receipt: {args.output}")
        return returncode
    finally:
        lock.unlink()


if __name__ == "__main__":
    raise SystemExit(main())
