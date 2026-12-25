"""Independent controls for advisory known-variance crossed power."""

from __future__ import annotations

import itertools
import runpy
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pytest

MODULE = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/t09_crossed_power.py"))


@dataclass(frozen=True, order=True)
class Artifact:
    identity: str
    model: str
    animal: str
    object: str
    interface: str
    prompt: str
    scenario: str
    replicate: int


def rows():
    result = []
    for m, a, o, p, r in itertools.product(
        ("a/m", "b/m"), ("heron", "pelican"), ("bicycle", "unicycle"), ("p1", "p2"), (1, 2, 3)
    ):
        artifact = Artifact(f"{m}/{a}/{o}/{p}/{r}", m, a, o, "ride", p, f"{a}/{o}", r)
        result.extend([(artifact, "a", "a/e1"), (artifact, "b", "b/e1")])
    return result


def scenario(failure=0.0):
    return {
        "baseline": 0.5,
        "failure_probability": failure,
        "sd": dict.fromkeys(MODULE["COMPONENTS"], 0.1),
    }


@pytest.mark.parametrize("contrast", MODULE["CONTRASTS"])
def test_weights_recover_declared_effect_and_equal_family_weight(contrast):
    original = rows()
    extra = (original[0][0], "a", "a/e2")
    design = MODULE["prepare"]([*original, extra], ("a/m", "b/m"), contrast, 3)
    assert design.weights.sum() == pytest.approx(0, abs=1e-14)
    assert design.weights @ design.effect == pytest.approx(1)
    a = original[0][0]
    w = {
        e: v
        for (artifact, _, e), v in zip(design.rows, design.weights, strict=True)
        if artifact == a
    }
    assert w["a/e1"] == pytest.approx(w["a/e2"])
    assert w["a/e1"] + w["a/e2"] == pytest.approx(w["b/e1"])


def test_extension_preserves_initial_assignments_and_identity():
    original = rows()
    extended = MODULE["extend"](original, 7)
    assert set(original) <= set(extended)
    assert len(extended) == len(original) * 7 // 3
    assert len(set(extended)) == len(extended)
    assert {a.replicate for a, _, _ in extended} == set(range(1, 8))
    assert extended == MODULE["extend"](list(reversed(original)), 7)


@pytest.mark.parametrize("failure", [0.0, 0.15])
def test_variance_matches_independent_dense_covariance(failure):
    design = MODULE["prepare"](rows(), ("a/m", "b/m"), "target-interaction-difference", 3)
    s = scenario(failure)
    covariance = np.zeros((len(design.rows), len(design.rows)))
    for name, codes in design.groups.items():
        covariance += s["sd"][name] ** 2 * (codes[:, None] == codes[None, :])
    artifact = design.groups["artifact"]
    same_artifact = artifact[:, None] == artifact[None, :]
    q = 1 - failure
    covariance *= q**2 + q * failure * same_artifact
    covariance += q * failure * s["baseline"] ** 2 * same_artifact
    reference = design.weights @ covariance @ design.weights
    assert MODULE["null_variance"](design, s)["total"] == pytest.approx(reference, abs=1e-14)


def test_common_scenario_and_evaluator_intercepts_cancel_without_failures():
    design = MODULE["prepare"](rows(), ("a/m", "b/m"), "mean-difference", 3)
    v = MODULE["null_variance"](design, scenario())
    assert v["scenario"] == pytest.approx(0, abs=1e-14)
    assert v["evaluator"] == pytest.approx(0, abs=1e-14)
    assert v["scenario-model"] > 0
    assert v["evaluator-model"] > 0


def test_monte_carlo_known_variance_matches_exact_normal_power():
    design = MODULE["prepare"](rows(), ("a/m", "b/m"), "mean-difference", 3)
    result = MODULE["simulate"](design, scenario(), [0.0, 0.1], draws=4000, seed=123)
    assert abs(result["null"]["rejection_rate"] - 0.05) < 0.02
    for effect in result["effects"]:
        assert abs(effect["power"] - effect["exact_gaussian_power"]) < 0.04
    assert result["effects"][0]["power"] == result["null"]["rejection_rate"]
    assert result["confirmatory_eligible"] is False


def test_failed_artifacts_remain_in_denominator_and_attenuate_effect():
    design = MODULE["prepare"](rows(), ("a/m", "b/m"), "mean-difference", 3)
    s = scenario(0.2)
    result = MODULE["simulate"](design, s, [0.2], draws=1500, seed=42)
    assert result == MODULE["simulate"](design, s, [0.2], draws=1500, seed=42)
    assert result["requested"] == 1500
    assert result["retained_failed_artifacts"] > 0
    assert result["effects"][0]["marginal_effect"] == pytest.approx(0.16)
    assert result["effects"][0]["exact_gaussian_power"] is None
    assert abs(result["effects"][0]["mean_estimate"] - 0.16) < 0.015


def test_duplicate_missing_and_mixed_family_assignments_refuse():
    original = rows()
    for bad in (
        [*original, *original[:1]],
        original[1:],
        [*original, (original[0][0], "b", "a/e1")],
    ):
        with pytest.raises(ValueError):
            MODULE["prepare"](bad, ("a/m", "b/m"), "mean-difference", 3)
    with pytest.raises(ValueError, match="replicates"):
        MODULE["extend"](original, 4)


@pytest.mark.parametrize("failure", [True, -0.1, 1.0, float("nan")])
def test_invalid_assumptions_refuse(failure):
    design = MODULE["prepare"](rows(), ("a/m", "b/m"), "mean-difference", 3)
    with pytest.raises(ValueError):
        MODULE["simulate"](design, scenario(failure), [0.1], draws=1000, seed=1)
