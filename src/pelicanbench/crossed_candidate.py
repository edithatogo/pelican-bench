"""Candidate-only Gaussian crossed covariance moments and conditional GLS.

This module does not implement or promote a frozen confirmatory estimator.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable
from dataclasses import dataclass
from statistics import NormalDist
from typing import Annotated, Any, Literal

import numpy as np
from numpy.typing import NDArray
from pydantic import Field

from .io import content_hash
from .models import StrictModel

CANDIDATE_VERSION = "t09-crossed-gaussian-moments-v1"
MAX_OBSERVATIONS = 1024
MAX_COLUMNS = 128
RANK_TOLERANCE = 1e-10
Identifier = Annotated[
    str,
    Field(strict=True, min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$"),
]
Matrix = NDArray[np.float64]


class CrossedObservation(StrictModel):
    """One measured outcome, retaining generation and repeated-rating identities."""

    observation_id: Identifier
    artifact_id: Identifier
    model_id: Identifier
    animal: Identifier
    mobile_object: Identifier
    interface_class: Identifier
    prompt_formulation: Identifier
    scenario_id: Identifier
    replicate: int = Field(strict=True, ge=1, le=100)
    evaluator_id: Identifier
    evaluator_group: Identifier
    occasion_id: Identifier
    outcome: float = Field(strict=True, allow_inf_nan=False, ge=-1e6, le=1e6)
    outcome_id: Identifier
    task_panel: Identifier
    condition_id: Identifier
    wave_id: Identifier
    assessment_kind: Literal["human", "automatic"]


class CrossedSpecification(StrictModel):
    """Explicit computational choices requiring separate prospective approval."""

    candidate_version: Literal["t09-crossed-gaussian-moments-v1"] = CANDIDATE_VERSION
    outcome_id: Identifier
    assessment_kind: Literal["human", "automatic"]
    family: Literal["gaussian-identity"] = "gaussian-identity"
    model_interface_interaction: bool = Field(default=True, strict=True)
    evaluator_artifact_interaction: bool = Field(default=False, strict=True)
    target_interaction: tuple[Identifier, Identifier] | None = None
    confidence: float = Field(default=0.95, strict=True, gt=0, lt=1, allow_inf_nan=False)


@dataclass(frozen=True)
class _Design:
    rows: tuple[CrossedObservation, ...]
    specification: CrossedSpecification
    matrix: Matrix
    column_names: tuple[str, ...]
    factor_levels: dict[str, list[str]]
    groups: dict[str, tuple[str, ...]]
    incidence: tuple[Matrix, ...]
    kernels: tuple[Matrix, ...]
    projection: Matrix
    gram: Matrix
    gram_scales: Matrix


def _full_rank(matrix: Matrix, label: str) -> None:
    singular = np.linalg.svd(matrix, compute_uv=False)
    if len(singular) < matrix.shape[1] or singular[-1] <= RANK_TOLERANCE * singular[0]:
        raise ValueError(f"{label} is rank deficient or numerically unidentified")


def _consistent(mapping: dict[Any, Any], key: Any, value: Any, label: str) -> None:
    if key in mapping and mapping[key] != value:
        raise ValueError(f"inconsistent {label} identity")
    mapping[key] = value


def _validate_rows(rows: tuple[CrossedObservation, ...], spec: CrossedSpecification) -> None:
    for field in ("outcome_id", "task_panel", "condition_id", "wave_id", "assessment_kind"):
        if len({getattr(row, field) for row in rows}) != 1:
            raise ValueError(f"one fit requires one {field}; no implicit pooling")
    if rows[0].outcome_id != spec.outcome_id or rows[0].assessment_kind != spec.assessment_kind:
        raise ValueError("outcome and assessment kind must match the candidate specification")
    identities: dict[str, dict[Any, Any]] = {
        name: {} for name in ("scenario", "artifact", "generation", "object", "judge")
    }
    observation_ids: set[str] = set()
    ratings: set[tuple[str, str, str, str]] = set()
    repeated: set[tuple[str, str]] = set()
    for row in rows:
        if row.observation_id in observation_ids:
            raise ValueError("duplicate observation_id")
        observation_ids.add(row.observation_id)
        rating = (row.artifact_id, row.evaluator_id, row.evaluator_group, row.occasion_id)
        if rating in ratings:
            raise ValueError("duplicate artifact/evaluator/group/occasion rating")
        ratings.add(rating)
        if rating[:2] in repeated and not spec.evaluator_artifact_interaction:
            raise ValueError("repeated ratings require the evaluator-artifact covariance component")
        repeated.add(rating[:2])
        scene = (row.animal, row.mobile_object, row.interface_class)
        generation = (row.model_id, row.scenario_id, row.prompt_formulation, row.replicate)
        _consistent(identities["scenario"], row.scenario_id, scene, "scenario")
        _consistent(
            identities["object"], row.mobile_object, row.interface_class, "object/interface"
        )
        _consistent(identities["artifact"], row.artifact_id, generation, "artifact")
        _consistent(identities["generation"], generation, row.artifact_id, "generation")
        if spec.assessment_kind == "automatic":
            _consistent(identities["judge"], row.evaluator_id, row.evaluator_group, "judge/family")


def _prepare(
    observations: Iterable[CrossedObservation], specification: CrossedSpecification
) -> _Design:
    spec = CrossedSpecification.model_validate(specification.model_dump(warnings=False))
    materialized = list(itertools.islice(observations, MAX_OBSERVATIONS + 1))
    if not 2 <= len(materialized) <= MAX_OBSERVATIONS:
        raise ValueError(f"candidate requires 2..{MAX_OBSERVATIONS} observations")
    rows = tuple(
        sorted(
            (
                CrossedObservation.model_validate(row.model_dump(warnings=False))
                for row in materialized
            ),
            key=lambda row: row.observation_id,
        )
    )
    _validate_rows(rows, spec)
    n = len(rows)
    columns: dict[str, Matrix] = {"intercept": np.ones(n, dtype=float)}
    levels: dict[str, list[str]] = {}
    for field in ("model_id", "animal", "interface_class", "prompt_formulation", "evaluator_group"):
        values = [getattr(row, field) for row in rows]
        levels[field] = sorted(set(values))
        if field != "evaluator_group" and len(levels[field]) < 2:
            raise ValueError(f"candidate requires at least two levels of {field}")
        for level in levels[field][:-1]:
            columns[f"{field}[{level}]"] = np.asarray(
                [int(value == level) - int(value == levels[field][-1]) for value in values],
                dtype=float,
            )
    for interface in levels["interface_class"]:
        objects = sorted({row.mobile_object for row in rows if row.interface_class == interface})
        levels[f"mobile_object@{interface}"] = objects
        if len(objects) < 2:
            raise ValueError("within-interface object contrasts require at least two objects")
        for obj in objects[:-1]:
            columns[f"mobile_object@{interface}[{obj}]"] = np.asarray(
                [
                    int(row.mobile_object == obj) - int(row.mobile_object == objects[-1])
                    for row in rows
                ],
                dtype=float,
            )
    model_columns = [name for name in columns if name.startswith("model_id[")]
    if spec.model_interface_interaction:
        interface_columns = [name for name in columns if name.startswith("interface_class[")]
        for left, right in itertools.product(model_columns, interface_columns):
            columns[f"{left}*{right}"] = columns[left] * columns[right]
    if spec.target_interaction is not None:
        animal, obj = spec.target_interaction
        indicator = np.asarray(
            [float(row.animal == animal and row.mobile_object == obj) for row in rows], dtype=float
        )
        if not np.any(indicator):
            raise ValueError("target interaction is absent from the observations")
        columns["target_interaction"] = indicator
        for name in model_columns:
            columns[f"{name}*target_interaction"] = columns[name] * indicator
    if len(columns) > MAX_COLUMNS or len(columns) + 2 > n:
        raise ValueError("fixed-effect design exceeds its column or residual-degree bound")
    matrix = np.column_stack(list(columns.values()))
    _full_rank(matrix, "fixed-effect design")
    q, _ = np.linalg.qr(matrix, mode="reduced")
    projection = np.eye(n) - q @ q.T
    evaluator_name = "rater" if spec.assessment_kind == "human" else "judge"
    labels = {
        "scenario": [row.scenario_id for row in rows],
        "replicate_artifact": [row.artifact_id for row in rows],
        evaluator_name: [row.evaluator_id for row in rows],
    }
    if spec.evaluator_artifact_interaction:
        labels["evaluator_artifact"] = [f"{row.evaluator_id}|{row.artifact_id}" for row in rows]
    groups: dict[str, tuple[str, ...]] = {}
    incidence: list[Matrix] = []
    kernels: list[Matrix] = [np.eye(n)]
    projected: list[Matrix] = [projection]
    for name, values in labels.items():
        groups[name] = tuple(sorted(set(values)))
        z = np.asarray([[float(value == level) for level in groups[name]] for value in values])
        incidence.append(z)
        kernels.append(z @ z.T)
        pz = projection @ z
        projected.append(pz @ pz.T)
    gram = np.asarray([[float(np.sum(a * b)) for b in projected] for a in projected])
    scales = np.sqrt(np.diag(gram))
    if np.any(scales <= RANK_TOLERANCE * max(scales)):
        raise ValueError("a covariance component is absorbed by the fixed-effect design")
    normalized_gram = gram / np.outer(scales, scales)
    _full_rank(normalized_gram, "projected covariance components")
    return _Design(
        rows,
        spec,
        matrix,
        tuple(columns),
        levels,
        groups,
        tuple(incidence),
        tuple(kernels),
        projection,
        normalized_gram,
        scales,
    )


def _nonnegative_moments(gram: Matrix, rhs: Matrix) -> Matrix:
    """Solve the small convex quadratic exactly over every nonnegative active face."""
    count = len(rhs)
    best = np.zeros(count)
    objective = 0.0
    tolerance = RANK_TOLERANCE * max(float(np.max(np.abs(rhs))), np.finfo(float).tiny)
    for size in range(1, count + 1):
        for active in itertools.combinations(range(count), size):
            indices = list(active)
            solution = np.linalg.solve(gram[np.ix_(indices, indices)], rhs[indices])
            if np.any(solution < -tolerance):
                continue
            candidate = np.zeros(count)
            candidate[indices] = np.maximum(solution, 0)
            value = float(candidate @ gram @ candidate - 2 * rhs @ candidate)
            if value < objective:
                best, objective = candidate, value
    gradient = gram @ best - rhs
    if np.any(gradient < -10 * tolerance) or np.any(np.abs(gradient[best > 0]) > 10 * tolerance):
        raise ValueError("nonnegative variance fit did not satisfy its optimality conditions")
    return best


def _gls(matrix: Matrix, outcome: Matrix, covariance: Matrix) -> tuple[Matrix, Matrix, Matrix]:
    """GLS and its covariance conditional on the supplied positive-definite covariance."""
    try:
        cholesky = np.linalg.cholesky(covariance)
        whitened = np.asarray(
            np.linalg.solve(cholesky, np.column_stack((matrix, outcome))), dtype=np.float64
        )
        x, y = whitened[:, :-1], whitened[:, -1]
        _full_rank(x, "whitened fixed-effect design")
        q, r = np.linalg.qr(x, mode="reduced")
        beta = np.linalg.solve(r, q.T @ y)
        inverse_r = np.linalg.solve(r, np.eye(r.shape[0]))
        beta_covariance = inverse_r @ inverse_r.T
        residual_precision = np.linalg.solve(
            cholesky.T, np.linalg.solve(cholesky, outcome - matrix @ beta)
        )
    except np.linalg.LinAlgError as error:
        raise ValueError("candidate covariance is not numerically positive definite") from error
    return (
        np.asarray(beta, dtype=np.float64),
        beta_covariance,
        np.asarray(residual_precision, dtype=np.float64),
    )


def _fit(design: _Design, outcome: Matrix) -> dict[str, Any]:
    residual = design.projection @ outcome
    if float(residual @ residual) <= RANK_TOLERANCE**2 * float(outcome @ outcome):
        raise ValueError("residual variation is unestimable at numerical precision")
    rhs = np.asarray([float(residual @ kernel @ residual) for kernel in design.kernels])
    variances = _nonnegative_moments(design.gram, rhs / design.gram_scales) / design.gram_scales
    if variances[0] <= 0:
        raise ValueError("positive residual variance is required; no artificial variance floor")
    covariance = sum(
        (variance * kernel for variance, kernel in zip(variances, design.kernels, strict=True)),
        start=np.zeros_like(design.kernels[0]),
    )
    beta, beta_covariance, precision_residual = _gls(design.matrix, outcome, covariance)
    critical = NormalDist().inv_cdf((1 + design.specification.confidence) / 2)
    errors = np.sqrt(np.diag(beta_covariance))
    return {
        "coefficients": {
            name: {
                "estimate": float(value),
                "conditional_standard_error": float(error),
                "conditional_interval": [
                    float(value - critical * error),
                    float(value + critical * error),
                ],
            }
            for name, value, error in zip(design.column_names, beta, errors, strict=True)
        },
        "conditional_coefficient_covariance": beta_covariance.tolist(),
        "variance_components": dict(
            zip(("residual", *design.groups), map(float, variances), strict=True)
        ),
        "boundary_components": [
            name
            for name, value in zip(("residual", *design.groups), variances, strict=True)
            if value == 0
        ],
        "conditional_random_effect_predictions": {
            name: dict(zip(levels, (variance * z.T @ precision_residual).tolist(), strict=True))
            for (name, levels), z, variance in zip(
                design.groups.items(), design.incidence, variances[1:], strict=True
            )
        },
    }


def fit_crossed_candidate(
    observations: Iterable[CrossedObservation], *, specification: CrossedSpecification
) -> dict[str, Any]:
    """Fit the segregated candidate, rejecting unidentified designs without estimates.

    No observations are dropped, aggregated, imputed or selected by outcome.
    Conditional intervals omit variance-component estimation uncertainty.
    """
    design = _prepare(observations, specification)
    outcome = np.asarray([row.outcome for row in design.rows], dtype=float)
    result = _fit(design, outcome)
    return {
        "schema_version": "pelicanbench.crossed-candidate-fit.v1",
        "candidate_version": CANDIDATE_VERSION,
        "method": "nonnegative-projected-covariance-moments/conditional-gls",
        "status": "candidate-fit",
        "evidence_level": "E2",
        "confirmatory_eligible": False,
        "empirical_release_claim_permitted": False,
        "independent_review_complete": False,
        "uncertainty_coverage_qualified": False,
        "variance_estimation_uncertainty_included": False,
        "interval_interpretation": "conditional on estimated covariance; not qualified confirmatory uncertainty",
        "specification": specification.model_dump(mode="json"),
        "specification_hash": content_hash(specification.model_dump(mode="json")),
        "input_hash": content_hash([row.model_dump(mode="json") for row in design.rows]),
        "observations": len(design.rows),
        "artifacts": len({row.artifact_id for row in design.rows}),
        "residual_degrees_of_freedom": len(design.rows) - len(design.column_names),
        "column_names": list(design.column_names),
        "factor_levels": design.factor_levels,
        "group_counts": {name: len(levels) for name, levels in design.groups.items()},
        "context": {
            name: getattr(design.rows[0], name)
            for name in ("task_panel", "condition_id", "wave_id", "outcome_id", "assessment_kind")
        },
        "numpy_version": np.__version__,
        "limits": {
            "observations": MAX_OBSERVATIONS,
            "fixed_columns": MAX_COLUMNS,
            "variance_components": 5,
            "active_faces": 32,
        },
        **result,
    }
