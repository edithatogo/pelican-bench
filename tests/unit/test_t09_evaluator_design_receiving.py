"""Verify full frozen allocation bindings and native projected-rank agreement."""

from __future__ import annotations

import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE = runpy.run_path(str(ROOT / "scripts/t09_evaluator_design.py"))


@pytest.mark.parametrize("role", MODULE["ROLES"])
def test_actual_allocation_native_rank_agreement(role, t09_runtime_root: Path):
    design = MODULE
    if t09_runtime_root != ROOT:
        design = runpy.run_path(str(t09_runtime_root / "scripts/t09_evaluator_design.py"))
    artifacts, judges, _ = design["load_frozen"](ROOT)
    panel = {j["family"]: j["judge_id"] for j in judges["judges"] if role in j["roles"]}
    assert len(artifacts) == 1152
    baseline = design["assign"](artifacts, panel, mode="frozen")
    assert not design["native_rank"](baseline, "family-plus-random")
    assert design["native_rank"](baseline, "pooled-random")
    overlap = design["assign"](artifacts, panel, mode="overlap", overlap=1)
    assert design["native_rank"](overlap, "family-plus-random")
    reserve = design["assign"](artifacts, panel, mode="reserve-overlap", overlap=1)
    assert design["native_rank"](reserve, "family-plus-random")
    excluded = [row for row in reserve if row[0].model.split("/", 1)[0] != row[1]]
    assert design["native_rank"](excluded, "family-plus-random")
