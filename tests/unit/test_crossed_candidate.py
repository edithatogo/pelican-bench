from __future__ import annotations

import json
import os
import runpy
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from pelicanbench import crossed_candidate as crossed
from pelicanbench.crossed_candidate import (
    CrossedSpecification,
    fit_crossed_candidate,
)

pytestmark = pytest.mark.unit


@pytest.fixture(scope="module")
def generate(root: Path):
    return runpy.run_path(str(root / "scripts/verify_crossed_candidate.py"))["synthetic_rows"]


@pytest.fixture(scope="module")
def rows(generate):
    return generate(20261215)


@pytest.fixture(scope="module")
def specification():
    return CrossedSpecification(
        outcome_id="synthetic-continuous-dimension", assessment_kind="human"
    )


def test_variance_moments_match_independent_balanced_one_way_anova():
    # Three groups, two observations each: (1,3), (3,5), (5,7).
    # MS_within = 6/3 = 2; MS_between = 16/2 = 8; tau² = (8-2)/2 = 3.
    # Residual-projected covariance traces are exactly [[5,4],[4,8]].
    gram = np.asarray([[5.0, 4.0], [4.0, 8.0]])
    rhs = np.asarray([22.0, 32.0])
    np.testing.assert_allclose(crossed._nonnegative_moments(gram, rhs), [2.0, 3.0], atol=1e-12)


def test_nonnegative_boundary_refits_other_components_instead_of_clipping():
    # (1,-1) in each of three groups has negative unconstrained group variance.
    # With that component fixed at zero, residual variance is SSE/(n-1)=6/5,
    # not the within-group ANOVA estimate 2.
    gram = np.asarray([[5.0, 4.0], [4.0, 8.0]])
    np.testing.assert_allclose(
        crossed._nonnegative_moments(gram, np.asarray([6.0, 0.0])), [1.2, 0.0], atol=1e-12
    )


def test_gls_matches_rational_inverse_variance_weighting():
    beta, covariance, _ = crossed._gls(
        np.ones((3, 1)), np.asarray([1.0, 2.0, 3.0]), np.diag([1.0, 4.0, 9.0])
    )
    assert beta[0] == pytest.approx(66 / 49)
    assert covariance[0, 0] == pytest.approx(36 / 49)


def test_shared_random_effects_do_not_treat_ratings_as_independent_replicates():
    kernel = np.kron(np.eye(3), np.ones((2, 2)))
    beta, covariance, _ = crossed._gls(
        np.ones((6, 1)),
        np.asarray([1.0, 3.0, 3.0, 5.0, 5.0, 7.0]),
        2 * np.eye(6) + 3 * kernel,
    )
    assert beta[0] == pytest.approx(4)
    assert covariance[0, 0] == pytest.approx(3 / 3 + 2 / 6)
    assert covariance[0, 0] > (3 + 2) / 6


def test_gls_rejects_indefinite_covariance_without_a_pseudoinverse():
    with pytest.raises(ValueError, match="positive definite"):
        crossed._gls(np.ones((2, 1)), np.asarray([1.0, 2.0]), np.asarray([[1.0, 2.0], [2.0, 1.0]]))


def test_candidate_fits_all_planned_effects_without_promoting_them(rows, specification):
    report = fit_crossed_candidate(rows, specification=specification)
    assert report["observations"] == 256
    assert report["artifacts"] == report["group_counts"]["replicate_artifact"] == 64
    assert report["group_counts"]["scenario"] == 8
    assert report["group_counts"]["rater"] == 4
    columns = report["column_names"]
    assert {
        "model_id[A]",
        "animal[heron]",
        "interface_class[occupy]",
        "prompt_formulation[explicit]",
        "evaluator_group[group0]",
    } <= set(columns)
    assert "mobile_object@ride[bicycle]" in columns
    assert "mobile_object@occupy[canoe]" in columns
    assert "model_id[A]*interface_class[occupy]" in columns
    assert report["evidence_level"] == "E2"
    for key in (
        "confirmatory_eligible",
        "empirical_release_claim_permitted",
        "independent_review_complete",
        "uncertainty_coverage_qualified",
        "variance_estimation_uncertainty_included",
    ):
        assert report[key] is False
    assert report["variance_components"]["residual"] > 0


def test_order_invariance_and_units_equivariance(rows, specification):
    original = fit_crossed_candidate(rows, specification=specification)
    reversed_rows = fit_crossed_candidate(reversed(rows), specification=specification)
    assert original == reversed_rows
    scaled = fit_crossed_candidate(
        [row.model_copy(update={"outcome": 3 * row.outcome + 2}) for row in rows],
        specification=specification,
    )
    for name, value in original["coefficients"].items():
        assert scaled["coefficients"][name]["estimate"] == pytest.approx(
            3 * value["estimate"] + (2 if name == "intercept" else 0), abs=1e-10
        )
    for name, value in original["variance_components"].items():
        assert scaled["variance_components"][name] == pytest.approx(9 * value, abs=1e-10)
    np.testing.assert_allclose(
        scaled["conditional_coefficient_covariance"],
        9 * np.asarray(original["conditional_coefficient_covariance"]),
        atol=1e-10,
    )


def test_automatic_judges_and_target_interaction_are_explicit_options(generate):
    observations = generate(11, assessment_kind="automatic")
    spec = CrossedSpecification(
        outcome_id="synthetic-continuous-dimension",
        assessment_kind="automatic",
        model_interface_interaction=False,
        target_interaction=("pelican", "bicycle"),
    )
    report = fit_crossed_candidate(observations, specification=spec)
    assert "judge" in report["variance_components"] and "rater" not in report["variance_components"]
    assert "target_interaction" in report["column_names"]
    assert "model_id[A]*target_interaction" in report["column_names"]
    assert "model_id[A]*interface_class[occupy]" not in report["column_names"]


def test_repeats_require_the_explicit_shared_pair_component(generate, specification):
    repeated = generate(12, setting="repeated")
    with pytest.raises(ValueError, match="repeated ratings"):
        fit_crossed_candidate(repeated, specification=specification)
    configured = specification.model_copy(update={"evaluator_artifact_interaction": True})
    report = fit_crossed_candidate(repeated, specification=configured)
    assert report["observations"] == 320 and report["artifacts"] == 64
    assert report["group_counts"]["evaluator_artifact"] == 256
    assert "evaluator_artifact" in report["variance_components"]


def test_known_target_effect_is_recovered_without_changing_other_adjustments(
    generate, specification
):
    spec = specification.model_copy(update={"target_interaction": ("pelican", "bicycle")})
    original = fit_crossed_candidate(generate(45), specification=spec)
    changed = fit_crossed_candidate(generate(45, setting="target"), specification=spec)
    for name, coefficient in original["coefficients"].items():
        added = {"target_interaction": 0.04, "model_id[A]*target_interaction": 0.02}.get(name, 0)
        assert changed["coefficients"][name]["estimate"] - coefficient["estimate"] == pytest.approx(
            added, abs=1e-10
        )
    assert changed["variance_components"] == pytest.approx(
        original["variance_components"], abs=1e-10
    )


def test_actual_repeated_draw_at_zero_residual_boundary_is_rejected(generate, specification):
    spec = specification.model_copy(update={"evaluator_artifact_interaction": True})
    with pytest.raises(ValueError, match="positive residual variance"):
        fit_crossed_candidate(generate(20263227, setting="repeated"), specification=spec)


@pytest.mark.parametrize(
    "problem", ["model-animal", "scenario-artifact", "judge-family", "singleton-artifact"]
)
def test_rank_or_covariance_nonidentification_raises_instead_of_estimates(
    rows, specification, problem
):
    if problem == "model-animal":
        values = [row for row in rows if (row.model_id == "A") == (row.animal == "heron")]
    elif problem == "scenario-artifact":
        values = [row.model_copy(update={"scenario_id": row.artifact_id}) for row in rows]
    elif problem == "judge-family":
        values = [
            row.model_copy(
                update={"evaluator_group": row.evaluator_id, "assessment_kind": "automatic"}
            )
            for row in rows
        ]
        specification = specification.model_copy(update={"assessment_kind": "automatic"})
    else:
        values = [row for row in rows if row.evaluator_id == "e0"]
    with pytest.raises(ValueError, match=r"rank deficient|unidentified|absorbed"):
        fit_crossed_candidate(values, specification=specification)


@pytest.mark.parametrize(
    "problem",
    ["observation", "rating", "artifact", "scenario", "object", "wave", "kind", "outcome"],
)
def test_relational_and_scope_errors_never_get_silently_dropped(rows, specification, problem):
    values = list(rows)
    if problem == "observation":
        values.append(rows[0])
    elif problem == "rating":
        values.append(rows[0].model_copy(update={"observation_id": "another-id"}))
    else:
        field, value = {
            "artifact": ("model_id", "B"),
            "scenario": ("animal", "different-animal"),
            "object": ("interface_class", "different-interface"),
            "wave": ("wave_id", "later"),
            "kind": ("assessment_kind", "automatic"),
            "outcome": ("outcome_id", "other-dimension"),
        }[problem]
        values[0] = rows[0].model_copy(update={field: value})
    with pytest.raises(ValueError):
        fit_crossed_candidate(values, specification=specification)


@pytest.mark.parametrize("bad", [True, "0.5", None, float("inf"), float("nan"), 10**400])
def test_untrusted_numeric_values_are_not_coerced(rows, specification, bad):
    values = [rows[0].model_copy(update={"outcome": bad}), *rows[1:]]
    with pytest.raises(ValueError):
        fit_crossed_candidate(values, specification=specification)


def test_missing_factors_zero_variation_and_resource_bounds(rows, specification):
    with pytest.raises(ValueError, match="at least two levels"):
        fit_crossed_candidate(
            [row for row in rows if row.model_id == "A"], specification=specification
        )
    with pytest.raises(ValueError, match="residual variation"):
        fit_crossed_candidate(
            [row.model_copy(update={"outcome": 0.5}) for row in rows], specification=specification
        )
    with pytest.raises(ValueError, match=r"2\.\.1024"):
        fit_crossed_candidate([], specification=specification)
    with pytest.raises(ValueError, match=r"2\.\.1024"):
        fit_crossed_candidate([rows[0]] * 1025, specification=specification)


@pytest.mark.parametrize(
    "problem", ["objects", "target", "specification", "generation", "judge-family"]
)
def test_incompatible_design_or_scientific_identity_is_rejected(rows, specification, problem):
    values = list(rows)
    if problem == "objects":
        values = [row for row in rows if row.mobile_object != "bicycle"]
    elif problem == "target":
        specification = specification.model_copy(update={"target_interaction": ("dog", "bicycle")})
    elif problem == "specification":
        specification = specification.model_copy(update={"outcome_id": "different"})
    elif problem == "generation":
        values[0] = rows[0].model_copy(update={"artifact_id": "same-generation-new-artifact"})
    else:
        values = [row.model_copy(update={"assessment_kind": "automatic"}) for row in rows]
        values[0] = values[0].model_copy(update={"evaluator_group": "different-family"})
        specification = specification.model_copy(update={"assessment_kind": "automatic"})
    with pytest.raises(ValueError):
        fit_crossed_candidate(values, specification=specification)


def test_simulation_receipt_exposes_coverage_and_rejected_draws(root):
    verify = runpy.run_path(str(root / "scripts/verify_crossed_candidate.py"))["verify_simulations"]
    report = verify(simulations=20, seed=20261215)
    assert report["status"] == "completed-with-rejections"
    assert report["all_requested_fits_succeeded"] is False
    assert report["coverage_qualified"] is False
    assert report["model_calls"] == report["empirical_observations"] == 0
    for setting in report["settings"]:
        assert setting["fitted"] + len(setting["failures"]) == 20
        for result in setting["coefficient_diagnostics"].values():
            assert (
                result["conditional_interval_coverage"]
                == result["conditional_interval_coverage_count"] / setting["fitted"]
            )
            low, high = result["coverage_wilson_interval"]
            assert 0 <= low < high <= 1
            assert abs(result["bias"]) < 5 * result["bias_monte_carlo_standard_error"]
    repeated = next(item for item in report["settings"] if item["setting"] == "repeated")
    assert repeated["failures"][0]["seed"] == 20263227
    assert repeated["variance_truths"]["evaluator_artifact"] == 0.0001
    assert repeated["mean_estimated_variances"]["evaluator_artifact"] > 0


@pytest.mark.parametrize(
    "arguments", [{"simulations": True}, {"simulations": 201}, {"seed": -1}, {"seed": True}]
)
def test_simulation_bounds_are_explicit(root, arguments):
    verify = runpy.run_path(str(root / "scripts/verify_crossed_candidate.py"))["verify_simulations"]
    with pytest.raises(ValueError):
        verify(**arguments)


def test_entry_script_retains_rejection_without_coefficients(root, rows, specification, tmp_path):
    spec_path, data_path, output = (
        tmp_path / name for name in ("spec.json", "rows.json", "result.json")
    )
    spec_path.write_text(specification.model_dump_json())
    data_path.write_text(
        json.dumps([row.model_dump(mode="json") for row in rows if row.model_id == "A"])
    )
    command = [
        sys.executable,
        str(root / "scripts/fit_crossed_candidate.py"),
        "--specification",
        str(spec_path),
        "--observations",
        str(data_path),
        "--output",
        str(output),
    ]
    completed = subprocess.run(
        command,
        cwd=root,
        env=os.environ | {"PYTHONPATH": str(root / "src")},
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert completed.returncode == 1
    report = json.loads(output.read_text())
    assert report["status"] == "rejected" and report["confirmatory_eligible"] is False
    assert "coefficients" not in report
    before = output.read_bytes()
    repeated = subprocess.run(
        command,
        cwd=root,
        env=os.environ | {"PYTHONPATH": str(root / "src")},
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert repeated.returncode == 2 and output.read_bytes() == before
