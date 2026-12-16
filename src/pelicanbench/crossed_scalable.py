"""Advisory grouped covariance moments, exact GLS and refitted bootstrap intervals.

The original dense candidate, frozen analysis and normative scorer are unchanged.
No report from this module authorizes confirmatory or empirical release claims.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Iterable
from dataclasses import dataclass
from statistics import NormalDist
from typing import Any, cast

import numpy as np
from numpy.typing import NDArray

from .crossed_candidate import (
    MAX_COLUMNS,
    RANK_TOLERANCE,
    CrossedObservation,
    CrossedSpecification,
    _full_rank,
    _nonnegative_moments,
    _validate_rows,
)
from .io import content_hash

CANDIDATE_VERSION = "t09-crossed-grouped-moments-bootstrap-v2"
MAX_OBSERVATIONS = 8192
MAX_EVALUATORS = 128
MAX_BOOTSTRAP_DRAWS = 1999
PRECISION_RESIDUAL_LIMIT = 1e-7
Matrix = NDArray[np.float64]
Codes = NDArray[np.int64]


@dataclass(frozen=True)
class Group:
    """One integer group code per observation, without an incidence matrix."""

    codes: Codes
    levels: tuple[str, ...]


def group_labels(values: Iterable[str]) -> Group:
    materialized = tuple(values)
    levels = tuple(sorted(set(materialized)))
    lookup = {value: index for index, value in enumerate(levels)}
    return Group(np.asarray([lookup[value] for value in materialized], dtype=np.int64), levels)


def _sum(group: Group, values: Matrix) -> Matrix:
    if values.ndim == 1:
        return cast(
            Matrix,
            np.asarray(np.bincount(group.codes, weights=values, minlength=len(group.levels))),
        )
    return cast(
        Matrix,
        np.column_stack(
            [
                np.bincount(group.codes, weights=column, minlength=len(group.levels))
                for column in values.T
            ]
        ),
    )


def projected_moment_gram(q: Matrix, groups: tuple[Group, ...]) -> Matrix:
    """Compute tr(P K_i P K_j) from cross-counts and thin QR identities."""
    n, p = q.shape
    gram = np.empty((len(groups) + 1, len(groups) + 1))
    gram[0, 0] = n - p
    kq = [_sum(group, q)[group.codes] for group in groups]
    qkq = [q.T @ value for value in kq]
    for i, group in enumerate(groups):
        projected_trace = n - float(np.sum(_sum(group, q) ** 2))
        if projected_trace <= RANK_TOLERANCE * n:
            raise ValueError("a covariance component is absorbed by the fixed-effect design")
        gram[i + 1, 0] = gram[0, i + 1] = projected_trace
        for j in range(i + 1):
            other = groups[j]
            _, counts = np.unique(group.codes * len(other.levels) + other.codes, return_counts=True)
            value = (
                float(counts @ counts)
                - 2 * float(np.sum(kq[i] * kq[j]))
                + float(np.sum(qkq[i] * qkq[j]))
            )
            gram[i + 1, j + 1] = gram[j + 1, i + 1] = value
    return gram


def _nested(child: Group, parent: Group) -> bool:
    pairs = np.unique(child.codes * len(parent.levels) + parent.codes)
    return len(pairs) == len(child.levels)


class GroupedPrecision:
    """Exact nested rank-one inverses plus a small crossed-evaluator solve."""

    def __init__(self, groups: dict[str, Group], variances: Matrix) -> None:
        self.groups = groups
        self.variances = np.asarray(variances, dtype=float)
        self.n = len(groups["scenario"].codes)
        if self.variances.shape != (len(groups) + 1,) or not np.isfinite(self.variances).all():
            raise ValueError("variance components must be finite and match the group inventory")
        if self.variances[0] <= 0 or np.any(self.variances < 0):
            raise ValueError("positive residual and nonnegative component variances required")
        if not 2 <= self.n <= MAX_OBSERVATIONS or any(
            len(group.codes) != self.n for group in groups.values()
        ):
            raise ValueError("covariance groups exceed the observation bound")
        self.evaluator_name = "rater" if "rater" in groups else "judge"
        self.evaluator = groups[self.evaluator_name]
        if len(self.evaluator.levels) > MAX_EVALUATORS:
            raise ValueError("crossed evaluator count exceeds the bounded Woodbury solve")
        nested_names = (["evaluator_artifact"] if "evaluator_artifact" in groups else []) + [
            "replicate_artifact",
            "scenario",
        ]
        for child, parent in itertools.pairwise(nested_names):
            if not _nested(groups[child], groups[parent]):
                raise ValueError("pair/artifact/scenario identities must be nested")
        component = dict(zip(("residual", *groups), self.variances, strict=True))
        unit_precision = np.ones(self.n) / component["residual"]
        self.updates: list[tuple[Group, Matrix, Matrix]] = []
        for name in nested_names:
            group = groups[name]
            denominator = 1 + component[name] * _sum(group, unit_precision)
            factor = component[name] / denominator
            self.updates.append((group, unit_precision.copy(), factor))
            unit_precision = unit_precision / denominator[group.codes]
        self.evaluator_variance = float(component[self.evaluator_name])
        self.hz: Matrix | None = None
        self.crossed_cholesky: Matrix | None = None
        if self.evaluator_variance:
            incidence = np.zeros((self.n, len(self.evaluator.levels)))
            incidence[np.arange(self.n), self.evaluator.codes] = 1
            self.hz = self._nested_apply(incidence)
            small = np.eye(len(self.evaluator.levels)) + self.evaluator_variance * _sum(
                self.evaluator, self.hz
            )
            self.crossed_cholesky = np.linalg.cholesky((small + small.T) / 2)

    def _nested_apply(self, values: Matrix) -> Matrix:
        result = np.asarray(values, dtype=float) / self.variances[0]
        for group, unit, factor in self.updates:
            summed = _sum(group, result)
            if result.ndim == 1:
                result -= unit * factor[group.codes] * summed[group.codes]
            else:
                result -= unit[:, None] * factor[group.codes, None] * summed[group.codes]
        return result

    def apply(self, values: Matrix) -> Matrix:
        result = self._nested_apply(values)
        if self.hz is not None and self.crossed_cholesky is not None:
            rhs = _sum(self.evaluator, result)
            weights = np.linalg.solve(
                self.crossed_cholesky.T, np.linalg.solve(self.crossed_cholesky, rhs)
            )
            result -= self.evaluator_variance * (self.hz @ weights)
        return result

    def covariance_action(self, values: Matrix) -> Matrix:
        result = self.variances[0] * values
        for variance, group in zip(self.variances[1:], self.groups.values(), strict=True):
            result = result + variance * _sum(group, values)[group.codes]
        return result


@dataclass(frozen=True)
class _GroupedGLSResult:
    beta: Matrix
    covariance: Matrix
    precision_residual: float
    weighted_design: Matrix


def _grouped_gls_result(
    matrix: Matrix, outcome: Matrix, precision: GroupedPrecision
) -> _GroupedGLSResult:
    """Checked GLS retaining the design action already computed with the outcome."""
    combined = np.column_stack((matrix, outcome))
    inverted = precision.apply(combined)
    residual = float(
        np.max(np.abs(precision.covariance_action(inverted) - combined))
        / max(1.0, float(np.max(np.abs(combined))))
    )
    if not np.isfinite(inverted).all() or residual > PRECISION_RESIDUAL_LIMIT:
        raise ValueError("grouped precision failed its explicit numerical residual bound")
    normal = matrix.T @ inverted[:, :-1]
    normal = (normal + normal.T) / 2
    _full_rank(normal, "GLS fixed-effect information")
    try:
        cholesky = np.linalg.cholesky(normal)
        beta = np.linalg.solve(cholesky.T, np.linalg.solve(cholesky, matrix.T @ inverted[:, -1]))
        inverse = np.linalg.solve(cholesky, np.eye(matrix.shape[1]))
    except np.linalg.LinAlgError as error:
        raise ValueError("grouped GLS information is not positive definite") from error
    return _GroupedGLSResult(beta, inverse.T @ inverse, residual, inverted[:, :-1])


def grouped_gls(
    matrix: Matrix, outcome: Matrix, precision: GroupedPrecision
) -> tuple[Matrix, Matrix, float]:
    """GLS with an explicit covariance/precision residual check."""
    result = _grouped_gls_result(matrix, outcome, precision)
    return result.beta, result.covariance, result.precision_residual


@dataclass(frozen=True)
class GroupedDesign:
    rows: tuple[CrossedObservation, ...]
    specification: CrossedSpecification
    matrix: Matrix
    q: Matrix
    column_names: tuple[str, ...]
    groups: dict[str, Group]
    gram: Matrix
    gram_scales: Matrix


def prepare_design(
    observations: Iterable[CrossedObservation], specification: CrossedSpecification
) -> GroupedDesign:
    """Retain the predecessor's contract and contrasts, without its dense matrices."""
    spec = CrossedSpecification.model_validate(specification.model_dump(warnings=False))
    materialized = list(itertools.islice(observations, MAX_OBSERVATIONS + 1))
    if not 2 <= len(materialized) <= MAX_OBSERVATIONS:
        raise ValueError(f"grouped candidate requires 2..{MAX_OBSERVATIONS} observations")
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
    columns: dict[str, Matrix] = {"intercept": np.ones(n)}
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
            [float(row.animal == animal and row.mobile_object == obj) for row in rows]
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
    evaluator = "rater" if spec.assessment_kind == "human" else "judge"
    groups = {
        "scenario": group_labels(row.scenario_id for row in rows),
        "replicate_artifact": group_labels(row.artifact_id for row in rows),
        evaluator: group_labels(row.evaluator_id for row in rows),
    }
    if len(groups[evaluator].levels) > MAX_EVALUATORS:
        raise ValueError("crossed evaluator count exceeds the bounded Woodbury solve")
    if spec.evaluator_artifact_interaction:
        groups["evaluator_artifact"] = group_labels(
            f"{row.evaluator_id}|{row.artifact_id}" for row in rows
        )
    raw_gram = projected_moment_gram(q, tuple(groups.values()))
    if np.any(np.diag(raw_gram) <= 0):
        raise ValueError("projected covariance components are numerically unidentified")
    scales = np.sqrt(np.diag(raw_gram))
    gram = raw_gram / np.outer(scales, scales)
    eigenvalues = np.linalg.eigvalsh(gram)
    if eigenvalues[0] <= RANK_TOLERANCE * eigenvalues[-1]:
        raise ValueError("projected covariance components are rank deficient or unidentified")
    return GroupedDesign(rows, spec, matrix, q, tuple(columns), groups, gram, scales)


def estimate_variances(design: GroupedDesign, outcome: Matrix) -> Matrix:
    residual = outcome - design.q @ (design.q.T @ outcome)
    residual_sum = float(residual @ residual)
    if residual_sum <= RANK_TOLERANCE**2 * float(outcome @ outcome):
        raise ValueError("residual variation is unestimable at numerical precision")
    rhs = np.asarray(
        [
            residual_sum,
            *[float(np.sum(_sum(group, residual) ** 2)) for group in design.groups.values()],
        ]
    )
    variances = _nonnegative_moments(design.gram, rhs / design.gram_scales) / design.gram_scales
    if variances[0] <= 0:
        raise ValueError("positive residual variance is required; no artificial variance floor")
    return variances


def _fit_vector(design: GroupedDesign, outcome: Matrix) -> tuple[Matrix, Matrix, Matrix, float]:
    variances = estimate_variances(design, outcome)
    precision = GroupedPrecision(design.groups, variances)
    beta, covariance, residual = grouped_gls(design.matrix, outcome, precision)
    return beta, covariance, variances, residual


def fit_crossed_scalable(
    observations: Iterable[CrossedObservation],
    *,
    specification: CrossedSpecification,
    bootstrap_draws: int = 199,
    seed: int = 20261215,
) -> dict[str, Any]:
    """Fit an advisory candidate; failed bootstrap draws are retained, never replaced."""
    if type(bootstrap_draws) is not int or not (
        bootstrap_draws == 0 or 19 <= bootstrap_draws <= MAX_BOOTSTRAP_DRAWS
    ):
        raise ValueError("bootstrap requires zero (point-only) or 19..1999 draws")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("bootstrap seed must be a nonnegative 32-bit integer")
    design = prepare_design(observations, specification)
    outcome = np.asarray([row.outcome for row in design.rows])
    beta, covariance, variances, precision_residual = _fit_vector(design, outcome)
    standard_errors = np.sqrt(np.diag(covariance))
    component_names = ("residual", *design.groups)
    rng = np.random.Generator(np.random.PCG64(seed))
    mean = design.matrix @ beta
    studentized: list[Matrix] = []
    draws: list[dict[str, Any]] = []
    for index in range(bootstrap_draws):
        generated = mean + rng.normal(0, math.sqrt(variances[0]), len(mean))
        for variance, group in zip(variances[1:], design.groups.values(), strict=True):
            generated += rng.normal(0, math.sqrt(variance), len(group.levels))[group.codes]
        try:
            fitted, fitted_covariance, refitted, draw_residual = _fit_vector(design, generated)
            errors = np.sqrt(np.diag(fitted_covariance))
            statistic = (fitted - beta) / errors
            if not np.isfinite(statistic).all() or np.any(errors <= 0):
                raise ValueError("bootstrap studentized statistic is not finite")
            studentized.append(statistic)
            draws.append(
                {
                    "index": index,
                    "status": "fitted",
                    "variance_components": dict(
                        zip(component_names, map(float, refitted), strict=True)
                    ),
                    "precision_residual": draw_residual,
                }
            )
        except (ValueError, np.linalg.LinAlgError) as error:
            draws.append({"index": index, "status": "rejected", "reason": str(error)})
    minimum_success = math.ceil(0.95 * bootstrap_draws)
    intervals: Matrix | None = None
    bootstrap_status = "not-requested"
    if bootstrap_draws:
        bootstrap_status = "insufficient-successful-refits"
        if len(studentized) >= minimum_success:
            alpha = (1 - design.specification.confidence) / 2
            quantiles = np.quantile(np.asarray(studentized), [alpha, 1 - alpha], axis=0)
            intervals = np.column_stack(
                (beta - quantiles[1] * standard_errors, beta - quantiles[0] * standard_errors)
            )
            bootstrap_status = "candidate-intervals-computed"
    critical = NormalDist().inv_cdf((1 + design.specification.confidence) / 2)
    return {
        "schema_version": "pelicanbench.crossed-scalable-fit.v2",
        "candidate_version": CANDIDATE_VERSION,
        "method": "grouped-nonnegative-moments/exact-gls/refitted-parametric-bootstrap-t",
        "evidence_level": "E2",
        "confirmatory_eligible": False,
        "empirical_release_claim_permitted": False,
        "independent_review_complete": False,
        "uncertainty_coverage_qualified": False,
        "variance_estimation_uncertainty_included": intervals is not None,
        "bootstrap_variance_components_refit": bool(bootstrap_draws),
        "specification": design.specification.model_dump(mode="json"),
        "input_hash": content_hash([row.model_dump(mode="json") for row in design.rows]),
        "observations": len(design.rows),
        "artifacts": len(design.groups["replicate_artifact"].levels),
        "column_names": list(design.column_names),
        "group_counts": {name: len(group.levels) for name, group in design.groups.items()},
        "precision_action_scaled_residual": precision_residual,
        "conditional_coefficient_covariance": covariance.tolist(),
        "variance_components": dict(zip(component_names, map(float, variances), strict=True)),
        "boundary_components": [
            name for name, value in zip(component_names, variances, strict=True) if value == 0
        ],
        "coefficients": {
            name: {
                "estimate": float(beta[index]),
                "conditional_standard_error": float(standard_errors[index]),
                "conditional_interval": [
                    float(beta[index] - critical * standard_errors[index]),
                    float(beta[index] + critical * standard_errors[index]),
                ],
                "bootstrap_interval": intervals[index].tolist() if intervals is not None else None,
            }
            for index, name in enumerate(design.column_names)
        },
        "bootstrap": {
            "method": "equal-tailed-studentized-parametric-refit",
            "seed": seed,
            "generator": "PCG64",
            "requested": bootstrap_draws,
            "fitted": len(studentized),
            "minimum_successful_refits": minimum_success,
            "status": bootstrap_status,
            "draws": draws,
            "replacement_draws": 0,
            "quantile_resolution": 1 / (bootstrap_draws + 1) if bootstrap_draws else None,
        },
        "limits": {
            "observations": MAX_OBSERVATIONS,
            "fixed_columns": MAX_COLUMNS,
            "evaluators": MAX_EVALUATORS,
            "bootstrap_draws": MAX_BOOTSTRAP_DRAWS,
        },
        "limitations": [
            "Refitting variance components does not by itself qualify interval coverage.",
            "Intervals may be unavailable when too many bootstrap refits reject.",
            "Boundary estimates, small evaluator counts and non-Gaussian outcomes require separate validation.",
            "One evaluator per fixed family remains unidentified under this specification.",
        ],
    }
