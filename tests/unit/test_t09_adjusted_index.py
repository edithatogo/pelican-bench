"""Deterministic independent controls for the finite-panel adjusted index."""

from __future__ import annotations

import itertools
import json
import runpy
from pathlib import Path
from statistics import mean

import pytest

from pelicanbench.statistics import Observation, estimate_interaction

ROOT = Path(__file__).resolve().parents[2]
MODULE = runpy.run_path(str(ROOT / "scripts/t09_adjusted_index.py"))
adjusted_index = MODULE["adjusted_index"]


def fixture(*, blocks=1, independence=False, effect=0.0, interface_effect=0.0, imbalance=False):
    animals = ["pelican", "heron"]
    objects = {
        "bicycle": ["ride", "rides_on"],
        "unicycle": ["ride", "rides_on"],
        "kayak": ["occupy", "paddles"],
        "canoe": ["occupy", "paddles"],
    }
    prompts = ["minimal", "explicit"]
    block_ids = [f"b{i}" for i in range(blocks)]
    plan = {
        "schema_version": "pelicanbench.t09-adjusted-index-input.v1",
        "context": {
            "model_id": "synthetic-model",
            "outcome_id": "synthetic-score",
            "task_panel": "synthetic-panel",
            "condition_id": "direct",
            "wave_id": "initial",
            "aggregation_id": "one-score-per-artifact",
        },
        "target": ["pelican", "bicycle"],
        "animals": animals,
        "objects": objects,
        "prompts": prompts,
        "blocks": block_ids,
        "independent_blocks_assumed": independence,
        "artifacts": {},
    }
    scores = {}
    for block, prompt, animal, obj in itertools.product(block_ids, prompts, animals, objects):
        ride = objects[obj][0] == "ride"
        target = animal == "pelican" and obj == "bicycle"
        count = 5 if imbalance and target else 1
        for replicate in range(count):
            identity = f"{block}/{prompt}/{animal}/{obj}/{replicate}"
            plan["artifacts"][identity] = [block, prompt, animal, obj]
            scores[identity] = (
                (0.65 if ride else 0.25)
                + 0.05 * (animal == "pelican")
                + 0.05 * (prompt == "explicit")
                + effect * target
                + interface_effect * (animal == "pelican" and ride)
            )
    return plan, scores


def test_nested_relation_false_positive_removed():
    plan, scores = fixture()
    result = adjusted_index(plan, scores)
    assert result["contrasts"]["all-other-objects"]["estimate"] == pytest.approx(0)
    assert result["contrasts"]["same-interface-and-relation"]["estimate"] == pytest.approx(0)
    assert result["confirmatory_eligible"] is False
    assert result["uncertainty_coverage_qualified"] is False


@pytest.mark.parametrize("effect", [0.2, -0.2])
def test_target_effect_recovers_full_increment(effect):
    plan, scores = fixture(effect=effect)
    result = adjusted_index(plan, scores)
    for contrast in result["contrasts"].values():
        assert contrast["estimate"] == pytest.approx(effect)


def test_same_interface_sensitivity_removes_animal_interface_effect():
    plan, scores = fixture(interface_effect=0.15)
    result = adjusted_index(plan, scores)
    assert result["contrasts"]["all-other-objects"]["estimate"] == pytest.approx(0.1)
    assert result["contrasts"]["same-interface-and-relation"]["estimate"] == pytest.approx(0)


def test_unequal_artifact_counts_do_not_change_factorial_weights():
    plan, scores = fixture(effect=0.15, imbalance=True)
    result = adjusted_index(plan, scores)
    assert result["contrasts"]["all-other-objects"]["estimate"] == pytest.approx(0.15)
    assert result["denominator"]["planned"] > 16


def test_missing_and_null_scores_keep_planned_denominator():
    plan, scores = fixture(effect=0.15)
    first, second = list(scores)[:2]
    del scores[first]
    scores[second] = None
    result = adjusted_index(plan, scores)
    assert result["denominator"] == {"planned": 16, "observed": 14, "absent": 1, "null": 1}
    assert result["status"] == "incomplete-outcomes"
    assert all(c["estimate"] is None for c in result["contrasts"].values())


def test_no_inference_from_singletons_or_undeclared_independence():
    for blocks, independence in [(1, True), (8, False), (8, True)]:
        plan, scores = fixture(blocks=blocks, independence=independence)
        result = adjusted_index(plan, scores)
        for contrast in result["contrasts"].values():
            assert contrast["estimate"] == pytest.approx(0)
            assert contrast["uncertainty"]["interval"] is None


def test_bootstrap_resamples_whole_blocks_deterministically():
    plan, scores = fixture(blocks=8, independence=True)
    effects = [i * 0.02 - 0.07 for i in range(8)]
    for identity, (block, _, animal, obj) in plan["artifacts"].items():
        if (animal, obj) == ("pelican", "bicycle"):
            scores[identity] += effects[int(block[1:])]
    a = adjusted_index(plan, scores, seed=81)
    b = adjusted_index(plan, dict(reversed(list(scores.items()))), seed=81)
    assert a == b
    for contrast in a["contrasts"].values():
        assert contrast["estimate"] == pytest.approx(mean(effects))
        assert list(contrast["block_estimates"].values()) == pytest.approx(effects)
        low, high = contrast["uncertainty"]["interval"]
        assert min(effects) <= low < 0 < high <= max(effects)
        assert contrast["uncertainty"]["qualified"] is False


@pytest.mark.parametrize("bad", [True, float("nan"), float("inf"), -0.1, 1.1, "0.5"])
def test_invalid_scores_rejected(bad):
    plan, scores = fixture()
    scores[next(iter(scores))] = bad
    with pytest.raises(ValueError, match="score"):
        adjusted_index(plan, scores)


def test_plan_cannot_omit_cells_or_admit_unplanned_scores():
    plan, scores = fixture()
    identity = next(iter(scores))
    del plan["artifacts"][identity]
    del scores[identity]
    with pytest.raises(ValueError, match="complete factorial"):
        adjusted_index(plan, scores)
    plan, scores = fixture()
    scores["unplanned"] = 0.5
    with pytest.raises(ValueError, match="unplanned"):
        adjusted_index(plan, scores)


def test_secondary_unavailable_if_no_same_interface_relation_comparator():
    plan, scores = fixture()
    plan["objects"]["unicycle"] = ["ride", "operates"]
    result = adjusted_index(plan, scores)
    assert result["contrasts"]["all-other-objects"]["estimate"] == pytest.approx(0)
    assert result["contrasts"]["same-interface-and-relation"]["estimate"] is None


def test_duplicate_json_keys_rejected(tmp_path):
    path = tmp_path / "duplicate.json"
    path.write_text('{"a":0.2,"a":0.3}')
    with pytest.raises(ValueError, match="duplicate"):
        MODULE["read_json"](path)


def test_output_is_finite_json_and_seed_is_strict():
    plan, scores = fixture()
    json.dumps(adjusted_index(plan, scores), allow_nan=False)
    with pytest.raises(ValueError, match="seed"):
        adjusted_index(plan, scores, seed=True)


def test_exact_historical_nested_relation_control():
    plan, _ = fixture()
    plan["prompts"] = ["v1"]
    plan["artifacts"] = {}
    scores = {}
    observations = []
    for animal, obj, replicate in itertools.product(plan["animals"], plan["objects"], range(1, 4)):
        identity = f"{animal}/{obj}/{replicate}"
        relation = plan["objects"][obj][1]
        score = 0.8 if relation == "rides_on" else 0.4
        plan["artifacts"][identity] = ["b0", "v1", animal, obj]
        scores[identity] = score
        observations.append(
            Observation(
                "synthetic-control",
                animal,
                obj,
                score,
                relation=relation,
                scenario_id=f"{animal}-{obj}",
                replicate=replicate,
            )
        )
    legacy = estimate_interaction(observations, bootstrap_samples=100, seed=1)[0]
    assert legacy.interaction == pytest.approx(-0.2)
    assert legacy.ci_low == legacy.ci_high
    assert len(observations) == 24
    result = adjusted_index(plan, scores)
    # Independent reconstruction of the frozen marginal formula, not a new scorer.
    rows = [(cell[2], cell[3], scores[key]) for key, cell in plan["artifacts"].items()]
    grand = mean(score for _, _, score in rows)
    frozen = (
        mean(score for a, o, score in rows if (a, o) == ("pelican", "bicycle"))
        - min(
            1.0,
            max(
                0.0,
                mean(score for a, _, score in rows if a == "pelican")
                + mean(score for _, o, score in rows if o == "bicycle")
                + mean(score for _, o, score in rows if plan["objects"][o][1] == "rides_on")
                - 2 * grand,
            ),
        )
    )
    assert frozen == pytest.approx(-0.2)
    assert result["contrasts"]["all-other-objects"]["estimate"] == pytest.approx(0)


def test_invalid_artifact_identity_and_context_reject():
    plan, scores = fixture()
    first = next(iter(plan["artifacts"]))
    plan["artifacts"][1] = plan["artifacts"].pop(first)
    scores[1] = scores.pop(first)
    with pytest.raises(ValueError, match="inventory"):
        adjusted_index(plan, scores)
    plan, scores = fixture()
    del plan["context"]["outcome_id"]
    with pytest.raises(ValueError, match="context"):
        adjusted_index(plan, scores)


def test_complete_prospective_shape_is_supported_without_inference():
    plan, _ = fixture(blocks=3)
    plan["animals"] = ["pelican", "heron", "dog", "octopus"]
    plan["objects"].update(
        {
            "electric-scooter": ["stand", "operates"],
            "skateboard": ["stand", "rides_on"],
            "tuk-tuk": ["sit", "drives"],
            "go-kart": ["sit", "drives"],
        }
    )
    plan["artifacts"] = {}
    scores = {}
    for cell in itertools.product(
        plan["blocks"], plan["prompts"], plan["animals"], plan["objects"]
    ):
        identity = "/".join(cell)
        plan["artifacts"][identity] = list(cell)
        scores[identity] = 0.5 + 0.2 * (cell[2:] == ("pelican", "bicycle"))
    result = adjusted_index(plan, scores)
    assert result["denominator"]["planned"] == 192
    assert result["contrasts"]["all-other-objects"]["estimate"] == pytest.approx(0.2)
    assert result["contrasts"]["all-other-objects"]["uncertainty"]["interval"] is None
