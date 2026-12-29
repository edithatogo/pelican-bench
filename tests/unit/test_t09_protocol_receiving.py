"""The live protocol and the historical lock have different roles in T09."""

import json
import runpy
from pathlib import Path

import pytest

CURRENT = "benchmark/protocol/v1-study-lock.json"
ARCHIVE = "benchmark/protocol/archive/v1-study-lock-r10.json"


@pytest.fixture(
    params=[
        ("qualify_t09_analysis.py", "bind_inputs", "INPUTS"),
        ("t09_evaluator_design.py", "load_frozen", "ANCHORS"),
    ]
)
def consumer(request, root: Path):
    script, entry, inputs = request.param
    module = runpy.run_path(str(root / "scripts" / script))
    return module[entry], module[inputs]


@pytest.mark.parametrize("name", [CURRENT, ARCHIVE])
@pytest.mark.parametrize("change", ["missing", "altered", "swapped"])
def test_each_lock_is_required_in_its_own_location(
    consumer, root: Path, tmp_path: Path, name: str, change: str
):
    check, _ = consumer
    for source, other in [(CURRENT, ARCHIVE), (ARCHIVE, CURRENT)]:
        if source == name and change == "missing":
            continue
        data = (root / source).read_bytes()
        if source == name:
            data = (root / other).read_bytes() if change == "swapped" else data + b" "
        path = tmp_path / source
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    if change == "missing":
        with pytest.raises(FileNotFoundError) as error:
            check(tmp_path)
        assert Path(error.value.filename) == tmp_path / name
    else:
        with pytest.raises(ValueError, match=f"input changed: {name}"):
            check(tmp_path)


def test_current_protocol_rejects_file_drift_even_with_both_locks_intact(
    consumer, root: Path, tmp_path: Path
):
    check, inputs = consumer
    lock = json.loads((root / CURRENT).read_bytes())
    assert lock["protocol_revision"] == "PB-PROTOCOL-2026.08-r11"
    assert (
        json.loads((root / ARCHIVE).read_bytes())["protocol_revision"] == "PB-PROTOCOL-2026.08-r10"
    )
    spec = json.loads((root / "benchmark/protocol/lock-spec.json").read_bytes())
    paths = {*inputs, ARCHIVE, spec["amendments_path"], spec["candidate_commitment_path"]}
    paths.update(item["path"] for item in lock["files"])
    for name in paths:
        source = (root / name).resolve(strict=True)
        path = tmp_path / source.relative_to(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(source.read_bytes())
    check(tmp_path)
    runner = tmp_path / "src/pelicanbench/runner.py"
    runner.write_bytes(runner.read_bytes() + b"\n")
    with pytest.raises(ValueError, match=r"r11 protocol verification failed.*runner\.py"):
        check(tmp_path)
