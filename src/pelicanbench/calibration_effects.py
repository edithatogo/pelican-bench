"""T07 adapter to the existing advisory crossed-effects candidate.

Inputs must already be admitted and use privacy-safe identifiers. This module
does not admit observations, authenticate consent, or qualify an estimator.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from itertools import islice
from typing import Any

import numpy as np

from .crossed_candidate import CrossedObservation, CrossedSpecification, _validate_rows
from .crossed_scalable import MAX_BOOTSTRAP_DRAWS, MAX_OBSERVATIONS, fit_crossed_scalable
from .io import content_hash

_STRATUM_FIELDS = ("assessment_kind", "outcome_id", "task_panel", "condition_id", "wave_id")
_MAX_STRATA = 64
_MAX_BOOTSTRAP_WORK = 2_000_000


def analyse_calibration_effects(
    observations: Iterable[Mapping[str, Any]],
    *,
    bootstrap_draws: int = 199,
    seed: int = 20261220,
) -> dict[str, Any]:
    """Fit separate diagnostic candidates; retain non-estimable strata explicitly.

    Actual evaluator/artifact repeats activate the existing repeated-pair
    covariance component. Malformed identities raise before their fit, whereas
    insufficient design support and numerical fit failures remain unavailable.
    """
    if type(bootstrap_draws) is not int or not (
        bootstrap_draws == 0 or 19 <= bootstrap_draws <= MAX_BOOTSTRAP_DRAWS
    ):
        raise ValueError("bootstrap requires zero (point-only) or 19..1999 draws")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("bootstrap seed must be a nonnegative 32-bit integer")
    materialized = list(islice(observations, MAX_OBSERVATIONS + 1))
    if len(materialized) > MAX_OBSERVATIONS:
        raise ValueError("calibration effects exceed the 8192-observation bound")
    if len(materialized) * (bootstrap_draws + 1) > _MAX_BOOTSTRAP_WORK:
        raise ValueError("calibration effects exceed the bounded observation/bootstrap work")
    rows: list[CrossedObservation] = []
    identifiers: set[str] = set()
    for raw in materialized:
        if not isinstance(raw, Mapping):
            raise ValueError("crossed calibration observation must be an object")
        row = CrossedObservation.model_validate(dict(raw), strict=True)
        if row.observation_id in identifiers:
            raise ValueError("duplicate observation_id")
        identifiers.add(row.observation_id)
        rows.append(row)
    rows.sort(key=lambda row: row.observation_id)
    grouped: dict[tuple[str, ...], list[CrossedObservation]] = defaultdict(list)
    for row in rows:
        grouped[tuple(getattr(row, field) for field in _STRATUM_FIELDS)].append(row)
    if len(grouped) > _MAX_STRATA:
        raise ValueError("calibration effects exceed the 64-stratum bound")

    strata: list[dict[str, Any]] = []
    for key, values in sorted(grouped.items()):
        repeated = len({(row.artifact_id, row.evaluator_id) for row in values}) < len(values)
        specification = CrossedSpecification(
            outcome_id=values[0].outcome_id,
            assessment_kind=values[0].assessment_kind,
            evaluator_artifact_interaction=repeated,
        )
        # Reuse identity validation outside the numerical-refusal handler.
        _validate_rows(tuple(values), specification)
        item: dict[str, Any] = {
            "stratum": dict(zip(_STRATUM_FIELDS, key, strict=True)),
            "observations": len(values),
            "artifacts": len({row.artifact_id for row in values}),
            "scenarios": len({row.scenario_id for row in values}),
            "evaluators": len({row.evaluator_id for row in values}),
            "evaluator_groups": len({row.evaluator_group for row in values}),
            "evaluator_artifact_interaction": repeated,
        }
        try:
            fitted = fit_crossed_scalable(
                values,
                specification=specification,
                bootstrap_draws=bootstrap_draws,
                seed=seed,
            )
        except (ValueError, np.linalg.LinAlgError) as error:
            item.update(status="unavailable", reason=str(error))
        else:
            item.update(status="candidate-estimates", fit=fitted)
        strata.append(item)

    fitted_count = sum(item["status"] == "candidate-estimates" for item in strata)
    return {
        "schema_version": "pelicanbench.t07-calibration-effects.v1",
        "status": "unavailable"
        if fitted_count == 0
        else "candidate-estimates"
        if fitted_count == len(strata)
        else "partially-estimable",
        "evidence_level": "E2",
        "confirmatory_eligible": False,
        "empirical_release_claim_permitted": False,
        "production_eligible": False,
        "uncertainty_coverage_qualified": False,
        "observations": len(rows),
        "input_hash": content_hash([row.model_dump(mode="json") for row in rows]),
        "fitted_strata": fitted_count,
        "strata": strata,
        "bootstrap_draws": bootstrap_draws,
        "seed": seed,
        "limits": {
            "observations": MAX_OBSERVATIONS,
            "strata": _MAX_STRATA,
            "observation_bootstrap_work": _MAX_BOOTSTRAP_WORK,
        },
        "limitations": [
            "Gaussian identity-link estimates for ordinal ratings and bounded probabilities are diagnostic only.",
            "Task variation uses recorded scenario identities; prompt formulations are not independent scenes.",
            "One evaluator per fixed family remains unidentified; roles and outcomes are not pooled.",
            "Numerical success does not establish consent, data admission or representative sampling.",
            "Existing interval-coverage and empirical-promotion gates remain unmet.",
            "Unavailable strata are retained without imputation, variance floors or fallback estimators.",
        ],
    }


__all__ = ["analyse_calibration_effects"]
