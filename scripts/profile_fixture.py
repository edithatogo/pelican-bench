#!/usr/bin/env python3
"""Profile the fixed public fixture in a resource-bounded Linux subprocess."""

from __future__ import annotations

import argparse
import cProfile
import gc
import hashlib
import importlib.metadata
import io
import json
import os
import platform
import pstats
import signal
import statistics
import subprocess  # nosec B404
import sys
import time
import tracemalloc
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SEED = 20260801
EPOCH = "1785628800"
MAX_FILE_BYTES = 16 * 1024 * 1024
FIXTURE = "benchmark/fixtures/svg/pelican-bicycle-valid.svg"


def _digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
    return "sha256:" + digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def snapshot_sources(root: Path) -> dict[str, Any]:
    """Bind the workload, complete Python source and dependency declarations."""
    paths = [
        root / name for name in (FIXTURE, "pyproject.toml", "uv.lock", "scripts/profile_fixture.py")
    ]
    paths.extend(sorted((root / "src/pelicanbench").rglob("*.py")))
    hashes = {}
    for path in paths:
        if not path.is_file() or path.is_symlink() or path.resolve() != path:
            raise ValueError(f"profile source must be a regular local file: {path}")
        hashes[path.relative_to(root).as_posix()] = _digest(path)
    canonical = json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()
    command = ["git", "--no-optional-locks", "-c", "core.fsmonitor=false"]
    revision = subprocess.run(  # nosec B603 B607: fixed read-only Git command
        [*command, "rev-parse", "HEAD"],
        cwd=root,
        text=True,
        capture_output=True,
        check=True,
        timeout=10,
    ).stdout.strip()
    status = subprocess.run(  # nosec B603 B607: explicit, workload-only path inventory
        [*command, "status", "--porcelain=v1", "--untracked-files=all", "--", *hashes],
        cwd=root,
        text=True,
        capture_output=True,
        check=True,
        timeout=10,
    ).stdout.splitlines()
    return {
        "git_commit": revision,
        "workload_source_status": status,
        "files": hashes,
        "content_id": "sha256:" + hashlib.sha256(canonical).hexdigest(),
    }


def output_fingerprint(directory: Path) -> dict[str, str]:
    """Check manifest fixity and fingerprint every emitted fixture file."""
    hashes = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError("fixture output must not contain symlinks")
        if path.is_file():
            if path.stat().st_size > MAX_FILE_BYTES:
                raise ValueError("fixture output exceeds the per-file resource guard")
            hashes[path.relative_to(directory).as_posix()] = _digest(path)
    manifest = json.loads((directory / "run-manifest.json").read_text())
    configuration = manifest["configuration"]
    if (
        manifest["seed"] != SEED
        or manifest["model_id"] != "pelicanbench/fixture"
        or configuration["task_count"] != 1
        or configuration["success_count"] != 1
        or configuration["failure_count"] != 0
    ):
        raise ValueError("fixture workload or success count changed")
    for artifact in manifest["artifacts"]:
        name = artifact["path"]
        if hashes.get(name) != artifact["sha256"]:
            raise ValueError(f"fixture artifact digest mismatch: {name}")
        if (directory / name).stat().st_size != artifact["bytes"]:
            raise ValueError(f"fixture artifact size mismatch: {name}")
    if not any(name.startswith("renders/") and name.endswith(".png") for name in hashes):
        raise ValueError("fixture produced no canonical PNG")
    return hashes


def run_guarded(
    command: list[str], *, output: Path, timeout: float, environment: dict[str, str]
) -> dict[str, Any]:
    """Keep logs on disk and kill the worker process group on wall-time expiry."""
    started = time.monotonic()
    with (
        (output / "worker.stdout.log").open("wb") as stdout,
        (output / "worker.stderr.log").open("wb") as stderr,
    ):
        process = subprocess.Popen(  # nosec B603: explicit Python worker, no shell
            command,
            stdout=stdout,
            stderr=stderr,
            env=environment,
            start_new_session=True,
        )
        timed_out = False
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            with suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=10)
    return {
        "exit_code": process.returncode,
        "timed_out": timed_out,
        "worker_wall_seconds": time.monotonic() - started,
    }


def _address_space_bytes() -> int:
    """Read Linux virtual mappings, including reserved arenas, rather than RSS."""
    pages = int(Path("/proc/self/statm").read_text().split()[0])
    return pages * os.sysconf("SC_PAGE_SIZE")


def _apply_limits(cpu_seconds: int, memory_mib: int) -> dict[str, int]:
    import resource

    applied = {}
    for name, requested in (
        ("RLIMIT_CPU", cpu_seconds),
        ("RLIMIT_AS", memory_mib * 1024 * 1024),
        ("RLIMIT_FSIZE", MAX_FILE_BYTES),
    ):
        resource_id = getattr(resource, name)
        prior = resource.getrlimit(resource_id)
        finite = [value for value in prior if value != resource.RLIM_INFINITY]
        limit = min(requested, *finite) if finite else requested
        if name == "RLIMIT_AS" and (mapped := _address_space_bytes()) > limit:
            raise RuntimeError(
                f"cannot establish RLIMIT_AS: {mapped} bytes already mapped exceed {limit} bytes"
            )
        resource.setrlimit(resource_id, (limit, limit))
        if name == "RLIMIT_AS" and _address_space_bytes() > limit:
            raise RuntimeError("virtual mappings exceeded RLIMIT_AS during guard setup")
        applied[name] = limit
    return applied


def _worker(arguments: argparse.Namespace, root: Path) -> None:
    import resource

    address_space_before_limits = _address_space_bytes()
    limits = _apply_limits(arguments.cpu_seconds, arguments.memory_mib)
    address_space_after_limits = _address_space_bytes()
    # Import and native-library initialization are outside the measured workload.
    import cairocffi

    from pelicanbench.adapters import CallableAdapter
    from pelicanbench.runner import run_benchmark
    from pelicanbench.semantic import StaticSemanticAssessor
    from pelicanbench.taskgen import heritage_task

    svg = (root / FIXTURE).read_text()
    output = arguments.output
    reference: dict[str, str] | None = None
    checked_runs: list[str] = []

    def run_once(name: str) -> None:
        result = run_benchmark(
            [heritage_task(seed=SEED)],
            CallableAdapter(
                lambda _task, _seed: svg, model_id="pelicanbench/fixture", model_revision="v1"
            ),
            output_directory=output / "runs" / name,
            seed=SEED,
            benchmark_commit="working-tree",
            environment_digest="local-fixture",
            semantic_assessor=StaticSemanticAssessor(),
        )
        if result.failures or len(result.scorecards) != 1 or not result.scorecards[0].valid:
            raise ValueError("public fixture failed its existing semantic and validity gates")

    def verify(name: str) -> None:
        nonlocal reference
        actual = output_fingerprint(output / "runs" / name)
        if reference is None:
            reference = actual
        elif reference != actual:
            raise ValueError(f"fixture outputs changed between profile passes: {name}")
        checked_runs.append("runs/" + name)

    for index in range(arguments.warmups):
        name = f"warmup-{index + 1:03d}"
        run_once(name)
        verify(name)

    samples = []
    for index in range(arguments.repeats):
        gc.collect()
        name = f"timing-{index + 1:03d}"
        wall_start, cpu_start = time.perf_counter_ns(), time.process_time_ns()
        run_once(name)
        cpu_ns, wall_ns = time.process_time_ns() - cpu_start, time.perf_counter_ns() - wall_start
        samples.append({"wall_seconds": wall_ns / 1e9, "cpu_seconds": cpu_ns / 1e9})
        verify(name)

    gc.collect()
    profiler = cProfile.Profile()
    profiler.runcall(run_once, "cprofile")
    profiler.dump_stats(str(output / "fixture.pstats"))
    text = io.StringIO()
    pstats.Stats(profiler, stream=text).strip_dirs().sort_stats("cumulative").print_stats(40)
    (output / "cprofile.txt").write_text(text.getvalue())
    verify("cprofile")

    gc.collect()
    tracemalloc.start()
    try:
        run_once("tracemalloc")
        current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    verify("tracemalloc")
    payload = {
        "resource_limits_applied": limits,
        "address_space": {
            "before_limits_bytes": address_space_before_limits,
            "after_limits_bytes": address_space_after_limits,
            "after_workload_bytes": _address_space_bytes(),
            "scope": "Linux /proc/self/statm virtual mappings, including reserved allocator arenas. Guard setup rejects mappings already above the effective RLIMIT_AS. New mappings are bounded; allocation within existing mappings remains possible. Not an RSS limit or a virtual-memory high-water measurement.",
        },
        "timing": {
            "instrumented": False,
            "warmups": arguments.warmups,
            "samples": samples,
            "median_wall_seconds": statistics.median(row["wall_seconds"] for row in samples),
            "median_cpu_seconds": statistics.median(row["cpu_seconds"] for row in samples),
            "scope": "Warm process; task/adapter construction, render, score and filesystem writes. Imports, explicit pre-trial garbage collection and output verification excluded.",
        },
        "python_memory": {
            "method": "separate tracemalloc pass after warmup",
            "current_bytes": current,
            "peak_bytes": peak,
            "scope": "Python-tracked allocations during this pass; excludes prior imports and native allocations not reported to tracemalloc.",
        },
        "process_peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
        "process_peak_rss_scope": "Linux whole-worker high-water RSS, including imports, warmups and profiler overhead; not per-trial or native-allocation attribution.",
        "outputs": {"identical": True, "checked_runs": checked_runs, "files": reference},
        "runtime": {
            "python": sys.version,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "available_cpu_count": os.process_cpu_count(),
            "cairo": cairocffi.cairo_version_string(),
            "packages": {
                name: importlib.metadata.version(name)
                for name in ("CairoSVG", "cairocffi", "numpy", "Pillow", "pydantic", "defusedxml")
            },
        },
        "profiling_artifacts": {
            name: _digest(output / name) for name in ("fixture.pstats", "cprofile.txt")
        },
    }
    _write_json(output / "worker-result.json", payload)


def main() -> int:
    """Keep diagnostics advisory while failing on crashes, drift and guard expiry."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("artifacts/fixture-profile"))
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--timeout-seconds", type=float, default=120)
    parser.add_argument("--cpu-seconds", type=int, default=60)
    parser.add_argument("--memory-mib", type=int, default=2048)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    arguments = parser.parse_args()
    if sys.platform != "linux":
        parser.error("this resource-bounded profiling lane is qualified on Linux")
    if not (
        2 <= arguments.repeats <= 50
        and 1 <= arguments.warmups <= 10
        and 1 <= arguments.timeout_seconds <= 600
        and 1 <= arguments.cpu_seconds <= 300
        and 256 <= arguments.memory_mib <= 4096
    ):
        parser.error(
            "require 2-50 repeats, 1-10 warmups, 1-600 wall seconds, 1-300 CPU seconds and 256-4096 MiB address space"
        )
    root = Path(__file__).resolve().parents[1]
    arguments.output = arguments.output.resolve()
    if arguments.worker:
        _worker(arguments, root)
        return 0
    if arguments.output.exists():
        parser.error("output already exists; retain prior evidence and choose a fresh directory")
    source = snapshot_sources(root)
    arguments.output.mkdir(parents=True, exist_ok=False)
    report: dict[str, Any] = {
        "schema_version": 1,
        "observed_at": datetime.now(UTC).isoformat(),
        "status": "failed",
        "source": source,
        "workload": {"fixture": FIXTURE, "seed": SEED, "source_date_epoch": EPOCH},
        "requested_limits": {
            "wall_seconds": arguments.timeout_seconds,
            "cpu_seconds": arguments.cpu_seconds,
            "address_space_mib": arguments.memory_mib,
            "file_bytes": MAX_FILE_BYTES,
        },
        "performance_threshold_enforced": False,
        "limits": [
            "Timing is diagnostic; no stable CI performance baseline or regression threshold is claimed.",
            "cProfile and tracemalloc run separately from the uninstrumented timing samples.",
            "Resource limits are execution guards, not benchmark performance budgets or a security sandbox.",
            "RLIMIT_AS limits new virtual mappings, not allocations within existing mappings; startup mappings must fit the effective limit. It is not an RSS ceiling.",
            "The fixed trusted fixture does not profile model calls, large corpora or untrusted-input behavior.",
        ],
    }
    inherited = ("PATH", "HOME", "TMPDIR", "LD_LIBRARY_PATH", "LANG", "LC_ALL")
    environment = {key: os.environ[key] for key in inherited if key in os.environ}
    environment.update(
        {
            "PYTHONPATH": str(root / "src"),
            "PYTHONHASHSEED": "0",
            "SOURCE_DATE_EPOCH": EPOCH,
            "OPENBLAS_NUM_THREADS": "1",
            "OMP_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
        }
    )
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--worker",
        "--output",
        str(arguments.output),
        "--repeats",
        str(arguments.repeats),
        "--warmups",
        str(arguments.warmups),
        "--cpu-seconds",
        str(arguments.cpu_seconds),
        "--memory-mib",
        str(arguments.memory_mib),
    ]
    worker = run_guarded(
        command, output=arguments.output, timeout=arguments.timeout_seconds, environment=environment
    )
    report["worker"] = worker
    after = snapshot_sources(root)
    report["source_unchanged"] = source["content_id"] == after["content_id"]
    if worker["exit_code"] == 0 and not worker["timed_out"] and report["source_unchanged"]:
        result = arguments.output / "worker-result.json"
        report["measurement"] = json.loads(result.read_text())
        report["worker_result_sha256"] = _digest(result)
        report["status"] = "passed"
    _write_json(arguments.output / "profile.json", report)
    print(
        json.dumps({"status": report["status"], "report": str(arguments.output / "profile.json")})
    )
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
