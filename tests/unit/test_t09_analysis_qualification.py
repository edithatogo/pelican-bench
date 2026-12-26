"""T09 qualification must expose frozen-design limitations without promoting them."""

import os
import runpy
import sys
from pathlib import Path

import pytest


@pytest.fixture
def qualification(root):
    return runpy.run_path(str(root / "scripts/qualify_t09_analysis.py"))


def test_imported_source_must_match_bound_checkout(qualification, root, monkeypatch, pytestconfig):
    # The native runner keeps canonical tests in the parent and loads behavior
    # from mutants/src. Neither tree may stand in for the other.
    source_root = root
    if "MUTANT_UNDER_TEST" in os.environ and Path.cwd() == root / "mutants":
        source_root = root / "mutants"
        assert pytestconfig.getini("pythonpath") == [source_root / "src"]
        with pytest.raises(ValueError, match="outside the requested checkout"):
            qualification["source_identity"](root)
    assert qualification["source_identity"](source_root)
    monkeypatch.setattr(
        sys.modules["pelicanbench.statistics"], "__file__", "/unrelated/statistics.py"
    )
    with pytest.raises(ValueError, match="outside the requested checkout: statistics"):
        qualification["source_identity"](source_root)


def test_protocol_binding_rejects_changed_input(qualification, root, tmp_path):
    expected = qualification["bind_inputs"](root)
    assert expected["protocol"]["checked_files"] == 61
    assert expected["protocol"]["valid"]
    path = next(iter(qualification["INPUTS"]))
    copy = tmp_path / path
    copy.parent.mkdir(parents=True)
    copy.write_text("{}")
    with pytest.raises(ValueError, match="input changed"):
        qualification["bind_inputs"](tmp_path)


def test_exact_prospective_allocation_rejects_singleton_judge_families(qualification, root):
    result = qualification["allocation_diagnostics"](root)
    assert (
        result["primary_artifacts"],
        result["primary_tasks"],
        result["primary_semantic_scenarios"],
    ) == (1152, 64, 32)
    assert (result["models"], result["objects"], result["interfaces"]) == (6, 8, 4)
    assert result["replicates"] == [1, 2, 3]
    assert result["all_planned_generations"] == 2178
    for role in result["roles"].values():
        assert not role["estimable"]
        assert not role["outcomes_measured_or_fitted"]
        assert set(role["evaluators_per_family"].values()) == {1}
        assert "absorbed" in role["reason"]
    assert not result["prospective_allocation_qualified"]


def test_frozen_index_negative_controls_remain_explicit(qualification):
    result = qualification["index_controls"]()
    cases = result["cases"]
    assert cases["balanced-additive"]["result"]["interaction"] == pytest.approx(0)
    nested = cases["nested-relation"]
    assert nested["generating_animal_object_interaction"] == 0
    assert nested["result"]["interaction"] == pytest.approx(-0.2)
    singleton = cases["singleton"]["result"]
    assert singleton["ci_low"] == singleton["ci_high"]
    assert not result["adjusted_interaction_qualified"]


def test_power_scope_and_missing_prospective_assumptions_are_retained(qualification, root):
    report = qualification["power_controls"](root)
    assert report["software_reference_passed"]
    assert not report["prospective_power_qualified"]
    prospective = report["prospective_specification_result"]
    assert not prospective["decision_eligible"]
    assert prospective["recommended_replicates"] is None
    assert len(prospective["missing_assumptions"]) == 6
