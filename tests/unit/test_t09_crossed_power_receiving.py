"""Receiving test against the actual frozen WP03 allocation, not placeholder outcomes."""

from __future__ import annotations

import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
POWER = runpy.run_path(str(ROOT / "scripts/t09_crossed_power.py"))
ALLOCATION = runpy.run_path(str(ROOT / "scripts/t09_evaluator_design.py"))


@pytest.mark.parametrize("role,expected", [("blind-open-set", 4032), ("prompt-aware-atomic", 5376)])
def test_frozen_reserve_allocation_and_advisory_extensions(role, expected):
    artifacts, judges, _ = ALLOCATION["load_frozen"](ROOT)
    panel = {j["family"]: j["judge_id"] for j in judges["judges"] if role in j["roles"]}
    initial = ALLOCATION["assign"](artifacts, panel, mode="reserve-overlap", overlap=1)
    assert len(initial) == expected
    assert POWER["assignment_digest"](initial) == ALLOCATION["digest"](
        [[a.identity, f, e] for a, f, e in initial]
    )
    for replicates in (3, 5, 7):
        rows = POWER["extend"](initial, replicates)
        assert len(rows) == expected * replicates // 3
        assert set(initial) <= set(rows)
        design = POWER["prepare"](
            rows,
            ("openai/gpt-5.6-terra", "anthropic/claude-sonnet-5"),
            "target-interaction-difference",
            replicates,
        )
        assert design.weights.sum() == pytest.approx(0, abs=1e-12)
        assert design.weights @ design.effect == pytest.approx(1)
