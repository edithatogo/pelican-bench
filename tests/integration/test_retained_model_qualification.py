from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from shutil import copytree
from typing import Any

import pytest

from pelicanbench import qualification_runner
from pelicanbench.adapters import CallableAdapter
from pelicanbench.io import content_hash, file_hash, read_json, write_json
from pelicanbench.models import BenchmarkTask
from pelicanbench.qualification import DEFAULT_MODEL_GATES
from pelicanbench.qualification_runner import (
    run_model_qualification,
    verify_retained_model_qualification,
)

pytestmark = pytest.mark.integration

IDENTITY = {
    "model_id": "fixture/retained-canary",
    "model_revision": "fixture-revision-1",
    "adapter_id": "callable",
    "benchmark_commit": "a" * 40,
    "environment_digest": "sha256:" + "b" * 64,
    "adapter_configuration_hash": content_hash({"synthetic_test_adapter": 1}),
}


def _plan(task: BenchmarkTask) -> dict[str, Any]:
    return {
        "benchmark_release": task.benchmark_release,
        "models": [IDENTITY["model_id"]],
        "gates": dict(DEFAULT_MODEL_GATES),
        "cells": [
            {
                "cell_id": f"fixture-{index}",
                "model_id": IDENTITY["model_id"],
                "task_id": task.task_id,
                "seed": index,
            }
            for index in range(9)
        ],
    }


@pytest.fixture(scope="module")
def retained(
    tmp_path_factory: pytest.TempPathFactory, heritage: BenchmarkTask, valid_svg: str
) -> Path:
    output = tmp_path_factory.mktemp("retained-canary")
    adapter = CallableAdapter(
        lambda task, seed: valid_svg,
        model_id=IDENTITY["model_id"],
        model_revision=IDENTITY["model_revision"],
    )
    # This exercises the operational record format with a local synthetic adapter;
    # it performs no provider calls and establishes no real model qualification.
    report = run_model_qualification(
        _plan(heritage),
        [heritage],
        adapter,
        output=output,
        benchmark_commit=IDENTITY["benchmark_commit"],
        environment_digest=IDENTITY["environment_digest"],
        adapter_configuration_hash=IDENTITY["adapter_configuration_hash"],
    )
    assert report["executed_cells"] == 9
    return output


@pytest.fixture
def evidence(retained: Path, tmp_path: Path) -> Path:
    return Path(copytree(retained, tmp_path / "evidence"))


def _verify(output: Path, task: BenchmarkTask, **overrides: Any) -> dict[str, Any]:
    arguments = {
        **IDENTITY,
        "expected_executed_cells": 9,
        "expected_resumed_cells": 0,
        **overrides,
    }
    return verify_retained_model_qualification(_plan(task), [task], output=output, **arguments)


def test_offline_verification_preserves_bytes_and_never_executes(
    evidence: Path, heritage: BenchmarkTask, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unexpected(*_args: Any, **_kwargs: Any) -> None:
        pytest.fail("offline verification attempted execution or a write")

    monkeypatch.setattr(qualification_runner, "run_benchmark", unexpected)
    monkeypatch.setattr(qualification_runner, "write_json", unexpected)
    before = {
        path.relative_to(evidence): file_hash(path)
        for path in evidence.rglob("*")
        if path.is_file()
    }
    assert _verify(evidence, heritage) == read_json(evidence / "qualification-report.json")
    after = {
        path.relative_to(evidence): file_hash(path)
        for path in evidence.rglob("*")
        if path.is_file()
    }
    assert after == before


@pytest.mark.parametrize("field", list(IDENTITY))
def test_offline_verification_requires_expected_identity(
    evidence: Path, heritage: BenchmarkTask, field: str
) -> None:
    changed = (
        "sha256:" + "c" * 64 if field.endswith("digest") or field.endswith("hash") else "different"
    )
    with pytest.raises(ValueError):
        _verify(evidence, heritage, **{field: changed})


@pytest.mark.parametrize("case", ["plan", "task", "cell-count"])
def test_offline_verification_binds_plan_and_task_bytes(
    evidence: Path, heritage: BenchmarkTask, case: str
) -> None:
    plan = _plan(heritage)
    task = heritage
    if case == "plan":
        plan["cells"][0]["seed"] += 20
    elif case == "task":
        task = heritage.model_copy(update={"prompt": heritage.prompt + " changed"})
    else:
        plan["cells"].pop()
    with pytest.raises(ValueError):
        verify_retained_model_qualification(plan, [task], output=evidence, **IDENTITY)


@pytest.mark.parametrize(
    "case",
    [
        "missing",
        "malformed",
        "context",
        "identity-hash",
        "outcome-hash",
        "result",
        "promotion",
        "totals",
        "resume",
        "coerced-count",
    ],
)
def test_offline_verification_rejects_report_claims_without_matching_evidence(
    evidence: Path, heritage: BenchmarkTask, case: str
) -> None:
    path = evidence / "qualification-report.json"
    report = read_json(path)
    if case == "missing":
        path.unlink()
    elif case == "malformed":
        write_json(path, [])
    else:
        if case == "context":
            report["evidence_context"] = "synthetic-fixture"
        elif case in {"identity-hash", "outcome-hash"}:
            report[case.replace("-", "_")] = "sha256:" + "0" * 64
        elif case == "result":
            report["results"][0]["qualified"] = not report["results"][0]["qualified"]
        elif case == "promotion":
            report["production_eligible"] = True
        elif case == "totals":
            report["executed_cells"] = 10
        elif case == "resume":
            report.update(executed_cells=0, resumed_cells=9)
        else:
            report["resumed_cells"] = False
        write_json(path, report)
    with pytest.raises((ValueError, OSError)):
        _verify(evidence, heritage)


@pytest.mark.parametrize(
    "case", ["artifact", "receipt-flags", "wrong-manifest", "missing-cell", "fixture-identity"]
)
def test_offline_verification_checks_all_retained_cells(
    evidence: Path, heritage: BenchmarkTask, case: str
) -> None:
    path = evidence / "cells/fixture-8.json"
    if case == "artifact":
        next((evidence / "runs/fixture-8/outputs").glob("*.svg")).write_text("changed")
    elif case == "missing-cell":
        path.unlink()
    elif case == "fixture-identity":
        identity = read_json(evidence / "qualification-identity.json")
        identity["evidence_context"] = "synthetic-fixture"
        write_json(evidence / "qualification-identity.json", identity)
    else:
        receipt = read_json(path)
        if case == "receipt-flags":
            receipt["outcome"]["first_attempt_success"] = False
        else:
            receipt["run_manifest"] = deepcopy(
                read_json(evidence / "cells/fixture-0.json")["run_manifest"]
            )
        receipt["record_hash"] = content_hash(
            {key: value for key, value in receipt.items() if key != "record_hash"}
        )
        write_json(path, receipt)
    with pytest.raises((ValueError, OSError)):
        _verify(evidence, heritage)


def test_offline_verification_accepts_honest_resume_counters(
    evidence: Path, heritage: BenchmarkTask
) -> None:
    def unexpected(_task: BenchmarkTask, seed: int) -> str:
        pytest.fail(f"resume unexpectedly generated seed {seed}")

    adapter = CallableAdapter(
        unexpected, model_id=IDENTITY["model_id"], model_revision=IDENTITY["model_revision"]
    )
    report = run_model_qualification(
        _plan(heritage),
        [heritage],
        adapter,
        output=evidence,
        benchmark_commit=IDENTITY["benchmark_commit"],
        environment_digest=IDENTITY["environment_digest"],
        adapter_configuration_hash=IDENTITY["adapter_configuration_hash"],
    )
    assert (
        _verify(evidence, heritage, expected_executed_cells=0, expected_resumed_cells=9) == report
    )
