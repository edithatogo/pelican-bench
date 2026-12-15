from __future__ import annotations

import hashlib
import json
import os
import pstats
import runpy
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def profile_module(root: Path):
    return runpy.run_path(str(root / "scripts/profile_fixture.py"))


@pytest.mark.skipif(
    sys.platform != "linux", reason="bounded fixture profiling is qualified on Linux"
)
def test_actual_profile_separates_measurement_and_verifies_outputs(
    root: Path, tmp_path: Path, profile_module
) -> None:
    output = tmp_path / "profile"
    completed = subprocess.run(
        [
            sys.executable,
            str(root / "scripts/profile_fixture.py"),
            "--output",
            str(output),
            "--repeats",
            "2",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert completed.returncode == 0, (
        completed.stdout
        + completed.stderr
        + (
            (output / "worker.stderr.log").read_text()
            if (output / "worker.stderr.log").exists()
            else ""
        )
    )
    report = json.loads((output / "profile.json").read_text())
    assert report["status"] == "passed" and report["source_unchanged"]
    assert report["performance_threshold_enforced"] is False
    measurement = report["measurement"]
    assert len(measurement["timing"]["samples"]) == 2
    assert measurement["timing"]["instrumented"] is False
    assert all(
        row["wall_seconds"] > 0 and row["cpu_seconds"] > 0
        for row in measurement["timing"]["samples"]
    )
    assert (
        measurement["python_memory"]["peak_bytes"]
        >= measurement["python_memory"]["current_bytes"]
        > 0
    )
    assert measurement["process_peak_rss_bytes"] > 0
    assert set(measurement["resource_limits_applied"]) == {
        "RLIMIT_CPU",
        "RLIMIT_AS",
        "RLIMIT_FSIZE",
    }
    runs = measurement["outputs"]["checked_runs"]
    assert len(runs) == 5
    for run in runs:
        assert profile_module["output_fingerprint"](output / run) == measurement["outputs"]["files"]
    for name, digest in measurement["profiling_artifacts"].items():
        assert digest == "sha256:" + hashlib.sha256((output / name).read_bytes()).hexdigest()
    functions = {key[2] for key in pstats.Stats(str(output / "fixture.pstats")).stats}
    assert {"run_benchmark", "render_svg"} <= functions
    assert report["source"]["files"]["scripts/profile_fixture.py"] == (
        "sha256:" + hashlib.sha256((root / "scripts/profile_fixture.py").read_bytes()).hexdigest()
    )
    # A real changed render must fail manifest fixity, not become a timing sample.
    render = next((output / runs[0] / "renders").glob("*.png"))
    render.write_bytes(render.read_bytes() + b"changed")
    with pytest.raises(ValueError, match="digest mismatch"):
        profile_module["output_fingerprint"](output / runs[0])
    # A second run cannot replace the existing measurements.
    before = (output / "profile.json").read_bytes()
    repeated = subprocess.run(
        [sys.executable, str(root / "scripts/profile_fixture.py"), "--output", str(output)],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert repeated.returncode != 0 and "output already exists" in repeated.stderr
    assert (output / "profile.json").read_bytes() == before


@pytest.mark.skipif(
    sys.platform != "linux", reason="process-group guard uses the Linux profiling lane"
)
def test_wall_guard_terminates_a_stuck_worker(tmp_path: Path, profile_module) -> None:
    started = time.monotonic()
    result = profile_module["run_guarded"](
        [sys.executable, "-c", "import time; time.sleep(30)"],
        output=tmp_path,
        timeout=0.2,
        environment={"PATH": os.environ.get("PATH", "")},
    )
    assert result["timed_out"] is True and result["exit_code"] != 0
    assert time.monotonic() - started < 10


@pytest.mark.skipif(
    sys.platform != "linux", reason="resource-limit enforcement is qualified on Linux"
)
def test_worker_address_space_limit_blocks_large_allocation(root: Path) -> None:
    code = (
        "import runpy, sys; "
        "module=runpy.run_path(sys.argv[1]); "
        "module['_apply_limits'](10, 256); "
        "bytearray(512 * 1024 * 1024)"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code, str(root / "scripts/profile_fixture.py")],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert completed.returncode != 0 and "MemoryError" in completed.stderr
