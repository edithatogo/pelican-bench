"""Isolated advisory profile REML candidate with explicit optimizer qualification.

SciPy is optional and imported only when fitting; the project runtime lock and
the frozen estimator remain unchanged. Ratios at a numerical ceiling reject.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import math
from collections.abc import Callable, Iterable
from operator import itemgetter
from typing import Any

import numpy as np

from .crossed_candidate import RANK_TOLERANCE, CrossedObservation, CrossedSpecification
from .crossed_scalable import (
    Group,
    GroupedDesign,
    GroupedPrecision,
    Matrix,
    _grouped_gls_result,
    _sum,
    prepare_design,
)
from .io import content_hash

CANDIDATE_VERSION = "t09-crossed-grouped-profile-reml-bootstrap-v3"
MAX_VARIANCE_RATIO = 1e6
STARTING_RATIOS = (0.1, 1.0, 10.0)
MAX_PROJECTED_GRADIENT = 1e-6
Optimizer = Callable[..., Any]


class REMLFitError(ValueError):
    """A failed optimization whose complete fixed-start attempts remain inspectable."""

    def __init__(self, message: str, attempts: list[dict[str, Any]]) -> None:
        super().__init__(message)
        self.attempts = attempts


def grouped_logdet(precision: GroupedPrecision) -> float:
    """Matrix determinant lemma at each nested and crossed covariance update."""
    value = precision.n * math.log(precision.variances[0])
    by_identity = {
        id(group): variance
        for group, variance in zip(precision.groups.values(), precision.variances[1:], strict=True)
    }
    for group, unit, _ in precision.updates:
        value += float(np.sum(np.log1p(by_identity[id(group)] * _sum(group, unit))))
    if precision.crossed_cholesky is not None:
        value += 2 * float(np.sum(np.log(np.diag(precision.crossed_cholesky))))
    return value


def precision_kernel_trace(precision: GroupedPrecision, target: Group) -> float:
    """tr(V^-1 Z Z') from weighted group intersections and small solves."""
    value = precision.n / precision.variances[0]
    for group, unit, factor in precision.updates:
        pairs, inverse = np.unique(
            group.codes * len(target.levels) + target.codes, return_inverse=True
        )
        sums = np.bincount(inverse, weights=unit)
        value -= float(np.sum(factor[pairs // len(target.levels)] * sums**2))
    if precision.hz is not None and precision.crossed_cholesky is not None:
        summed = _sum(target, precision.hz)
        whitened = np.linalg.solve(precision.crossed_cholesky, summed.T)
        value -= precision.evaluator_variance * float(np.sum(whitened**2))
    return value


class ProfileREML:
    """Profile negative restricted log likelihood per residual degree of freedom.

    For R=I+sum(lambda_k K_k), Q=y' P_R y and d=n-p, the minimized
    objective (omitting constants) is [log|R|+log|X'R^-1X|+d log(Q/d)]/(2d).
    The derivative in lambda_k is [tr(P_R K_k)-d y'P_R K_k P_R y/Q]/(2d).
    eta=log1p(lambda) contributes the positive chain factor 1+lambda.
    """

    def __init__(self, design: GroupedDesign, outcome: Matrix) -> None:
        self.design = design
        self.outcome = np.asarray(outcome, dtype=float)
        self.degrees_of_freedom = len(outcome) - design.matrix.shape[1]
        residual = outcome - design.q @ (design.q.T @ outcome)
        if float(residual @ residual) <= RANK_TOLERANCE**2 * float(outcome @ outcome):
            raise ValueError("REML residual variation is unestimable; no variance floor")
        self.last_eta: Matrix | None = None
        self.last_state: dict[str, Any] | None = None

    def state(self, eta: Matrix) -> dict[str, Any]:
        if self.last_eta is not None and np.array_equal(eta, self.last_eta):
            if self.last_state is None:
                raise RuntimeError("missing cached REML state")
            return self.last_state
        if eta.shape != (len(self.design.groups),) or not np.isfinite(eta).all() or np.any(eta < 0):
            raise ValueError("REML parameters must be finite nonnegative variance ratios")
        ratios = np.expm1(eta)
        if np.any(ratios > MAX_VARIANCE_RATIO * (1 + 1e-12)):
            raise ValueError("REML variance-ratio search bound exceeded")
        precision = GroupedPrecision(self.design.groups, np.asarray([1.0, *ratios]))
        fitted = _grouped_gls_result(self.design.matrix, self.outcome, precision)
        beta = fitted.beta
        conditional = fitted.covariance
        residual = self.outcome - self.design.matrix @ beta
        weighted_residual = precision.apply(residual)
        quadratic = float(residual @ weighted_residual)
        sigma2 = quadratic / self.degrees_of_freedom
        if not math.isfinite(sigma2) or sigma2 <= 0:
            raise ValueError("REML profiled residual variance is not positive")
        sign, logdet_conditional = np.linalg.slogdet(conditional)
        if sign != 1:
            raise ValueError("REML fixed-effect information is not positive definite")
        objective = (
            0.5
            * (
                grouped_logdet(precision)
                - logdet_conditional
                + self.degrees_of_freedom * math.log(sigma2)
            )
            / self.degrees_of_freedom
        )
        weighted_design = fitted.weighted_design
        gradient = []
        for ratio, group in zip(ratios, self.design.groups.values(), strict=True):
            grouped_x = _sum(group, weighted_design)
            projection_trace = precision_kernel_trace(precision, group) - float(
                np.sum(conditional * (grouped_x.T @ grouped_x))
            )
            quadratic_derivative = float(np.sum(_sum(group, weighted_residual) ** 2))
            gradient.append(
                0.5
                / self.degrees_of_freedom
                * (projection_trace - self.degrees_of_freedom * quadratic_derivative / quadratic)
                * (1 + ratio)
            )
        state = {
            "objective": float(objective),
            "gradient": np.asarray(gradient),
            "ratios": ratios,
            "beta": beta,
            "covariance": sigma2 * conditional,
            "variances": sigma2 * np.asarray([1.0, *ratios]),
            "precision_residual": fitted.precision_residual,
        }
        if not math.isfinite(objective) or not np.isfinite(state["gradient"]).all():
            raise ValueError("REML objective or derivative is not finite")
        self.last_eta = eta.copy()
        self.last_state = state
        return state

    def value_gradient(self, eta: Matrix) -> tuple[float, Matrix]:
        state = self.state(eta)
        return state["objective"], state["gradient"]


def projected_gradient(eta: Matrix, gradient: Matrix) -> float:
    # At a zero variance, a positive objective derivative points outside the
    # feasible descent cone and therefore satisfies the lower-bound KKT rule.
    projected = np.where(eta <= 1e-8, np.minimum(gradient, 0), gradient)
    return float(np.max(np.abs(projected)))


def _optional_optimizer() -> Optimizer:
    try:
        version = importlib.metadata.version("scipy")
    except importlib.metadata.PackageNotFoundError as error:
        raise ValueError(
            "REML fitting requires the separately pinned optional SciPy runtime"
        ) from error
    if version != "1.17.0":
        raise ValueError("REML fitting requires the reviewed scipy==1.17.0 runtime")
    return importlib.import_module("scipy.optimize").minimize


def fit_reml_vector(
    design: GroupedDesign, outcome: Matrix, *, optimizer: Optimizer | None = None
) -> tuple[Matrix, Matrix, Matrix, dict[str, Any]]:
    objective = ProfileREML(design, outcome)
    minimize = optimizer if optimizer is not None else _optional_optimizer()
    attempts: list[dict[str, Any]] = []
    acceptable: list[tuple[float, dict[str, Any], int]] = []
    ceiling = math.log1p(MAX_VARIANCE_RATIO)
    for initial in STARTING_RATIOS:
        try:
            result = minimize(
                objective.value_gradient,
                np.full(len(design.groups), math.log1p(initial)),
                jac=True,
                method="L-BFGS-B",
                bounds=[(0.0, ceiling)] * len(design.groups),
                options={"maxiter": 250, "maxfun": 2000, "ftol": 1e-12, "gtol": 1e-8},
            )
            state = objective.state(np.asarray(result.x))
            kkt = projected_gradient(np.asarray(result.x), state["gradient"])
            ceiling_reached = bool(np.any(state["ratios"] >= MAX_VARIANCE_RATIO * (1 - 1e-8)))
            accepted = (
                bool(result.success) and not ceiling_reached and kkt <= MAX_PROJECTED_GRADIENT
            )
            attempts.append(
                {
                    "initial_ratio": initial,
                    "optimizer_success": bool(result.success),
                    "optimizer_status": int(result.status),
                    "message": str(result.message)[:512],
                    "iterations": int(result.nit),
                    "function_evaluations": int(result.nfev),
                    "profile_objective": state["objective"],
                    "variance_ratios": state["ratios"].tolist(),
                    "projected_gradient_maximum": kkt,
                    "ceiling_reached": ceiling_reached,
                    "accepted": accepted,
                }
            )
            if accepted:
                acceptable.append((state["objective"], state, len(attempts) - 1))
        except (ValueError, np.linalg.LinAlgError) as error:
            attempts.append({"initial_ratio": initial, "accepted": False, "reason": str(error)})
    if not acceptable:
        raise REMLFitError(
            "REML found no converged interior or valid zero-boundary optimum", attempts
        )
    _, chosen, index = min(acceptable, key=itemgetter(0))
    return (
        chosen["beta"],
        chosen["covariance"],
        chosen["variances"],
        {
            "attempts": attempts,
            "selected_attempt": index,
            "profile_objective": chosen["objective"],
            "residual_degrees_of_freedom": objective.degrees_of_freedom,
            "precision_action_scaled_residual": chosen["precision_residual"],
            "fallback_estimator_used": False,
        },
    )


def fit_crossed_reml(
    observations: Iterable[CrossedObservation],
    *,
    specification: CrossedSpecification,
    bootstrap_draws: int = 199,
    seed: int = 20261215,
) -> dict[str, Any]:
    if type(bootstrap_draws) is not int or not (
        bootstrap_draws == 0 or 19 <= bootstrap_draws <= 1999
    ):
        raise ValueError("bootstrap requires zero (point-only) or 19..1999 draws")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("bootstrap seed must be a nonnegative 32-bit integer")
    design = prepare_design(observations, specification)
    outcome = np.asarray([row.outcome for row in design.rows])
    beta, covariance, variances, solver = fit_reml_vector(design, outcome)
    standard_errors = np.sqrt(np.diag(covariance))
    component_names = ("residual", *design.groups)
    mean = design.matrix @ beta
    rng = np.random.Generator(np.random.PCG64(seed))
    studentized: list[Matrix] = []
    draws = []
    for index in range(bootstrap_draws):
        generated = mean + rng.normal(0, math.sqrt(variances[0]), len(mean))
        for variance, group in zip(variances[1:], design.groups.values(), strict=True):
            generated += rng.normal(0, math.sqrt(variance), len(group.levels))[group.codes]
        try:
            fitted, fitted_covariance, refitted, fitted_solver = fit_reml_vector(design, generated)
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
                    "solver": fitted_solver,
                }
            )
        except (ValueError, np.linalg.LinAlgError) as error:
            draws.append(
                {
                    "index": index,
                    "status": "rejected",
                    "reason": str(error),
                    "attempts": getattr(error, "attempts", []),
                }
            )
    minimum_success = math.ceil(0.95 * bootstrap_draws)
    intervals = None
    status = "not-requested"
    if bootstrap_draws:
        status = "insufficient-successful-refits"
        if len(studentized) >= minimum_success:
            alpha = (1 - specification.confidence) / 2
            quantiles = np.quantile(np.asarray(studentized), [alpha, 1 - alpha], axis=0)
            # Root t*=(beta* - beta_hat)/se*. Inversion reverses the quantile order.
            intervals = np.column_stack(
                (beta - quantiles[1] * standard_errors, beta - quantiles[0] * standard_errors)
            )
            status = "candidate-intervals-computed"
    return {
        "schema_version": "pelicanbench.crossed-reml-fit.v3",
        "candidate_version": CANDIDATE_VERSION,
        "method": "grouped-profile-reml/refitted-parametric-bootstrap-t",
        "evidence_level": "E2",
        "confirmatory_eligible": False,
        "empirical_release_claim_permitted": False,
        "independent_review_complete": False,
        "uncertainty_coverage_qualified": False,
        "variance_estimation_uncertainty_included": intervals is not None,
        "bootstrap_variance_components_refit": bool(bootstrap_draws),
        "input_hash": content_hash([row.model_dump(mode="json") for row in design.rows]),
        "specification": specification.model_dump(mode="json"),
        "observations": len(design.rows),
        "artifacts": len(design.groups["replicate_artifact"].levels),
        "column_names": list(design.column_names),
        "group_counts": {name: len(group.levels) for name, group in design.groups.items()},
        "conditional_coefficient_covariance": covariance.tolist(),
        "variance_components": dict(zip(component_names, map(float, variances), strict=True)),
        "boundary_components": [
            name for name, value in zip(component_names, variances, strict=True) if value == 0
        ],
        "solver": solver,
        "coefficients": {
            name: {
                "estimate": float(beta[index]),
                "conditional_standard_error": float(standard_errors[index]),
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
            "status": status,
            "draws": draws,
            "replacement_draws": 0,
            "quantile_resolution": 1 / (bootstrap_draws + 1) if bootstrap_draws else None,
        },
        "limitations": [
            "REML and variance refitting do not establish finite-sample interval coverage.",
            "Zero random-effect components are allowed; numerical ceiling optima reject.",
            "The original observation and factor identifiability requirements remain in force.",
        ],
    }
