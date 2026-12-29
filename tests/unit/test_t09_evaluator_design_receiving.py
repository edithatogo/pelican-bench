"""Verify full frozen allocation bindings and native projected-rank agreement."""

from __future__ import annotations

import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = Path("scripts/t09_evaluator_design.py")


@pytest.mark.parametrize("role", runpy.run_path(str(ROOT / SCRIPT))["ROLES"])
def test_actual_allocation_native_rank_agreement(role, t09_runtime_root: Path):
    module = runpy.run_path(str(t09_runtime_root / SCRIPT))
    artifacts, judges, _ = module["load_frozen"](ROOT)
    panel = {j["family"]: j["judge_id"] for j in judges["judges"] if role in j["roles"]}
    assert len(artifacts) == 1152
    baseline = module["assign"](artifacts, panel, mode="frozen")
    assert not module["native_rank"](baseline, "family-plus-random")
    assert module["native_rank"](baseline, "pooled-random")
    overlap = module["assign"](artifacts, panel, mode="overlap", overlap=1)
    assert module["native_rank"](overlap, "family-plus-random")
    reserve = module["assign"](artifacts, panel, mode="reserve-overlap", overlap=1)
    assert module["native_rank"](reserve, "family-plus-random")
    excluded = [row for row in reserve if row[0].model.split("/", 1)[0] != row[1]]
    assert module["native_rank"](excluded, "family-plus-random")
