"""Advisory T09 interval alternatives; no estimator or promotion authority."""

from __future__ import annotations

import math
from collections.abc import Sequence
from statistics import NormalDist

import numpy as np
from numpy.typing import NDArray

Matrix = NDArray[np.float64]
METHODS = (
    "normal",
    "residual-t",
    "satterthwaite-expected-information",
    "percentile",
    "basic",
    "bootstrap-t",
    "absolute-bootstrap-t",
    "bias-corrected",
)


def intervals(
    estimate: float,
    se: float,
    draws: Sequence[tuple[float, float]],
    requested: int,
    *,
    confidence: float = 0.95,
    residual_t: float | None = None,
    satterthwaite_t: float | None = None,
) -> dict[str, list[float] | None]:
    """Use common successful (estimate, SE) refits; keep the requested denominator.

    The t critical values are supplied by the separately pinned reference runtime.
    Bias correction is BC, not BCa: no unsupported crossed jackknife is assumed.
    """
    if not (math.isfinite(estimate) and math.isfinite(se) and se > 0):
        raise ValueError("finite point estimate and positive standard error required")
    if not 0 < confidence < 1:
        raise ValueError("confidence must be strictly between zero and one")
    if type(requested) is not int or not (requested == 0 or 19 <= requested <= 1999):
        raise ValueError("requested refits must be zero or 19..1999")
    if len(draws) > requested:
        raise ValueError("successful refits exceed requested refits")
    for critical in (residual_t, satterthwaite_t):
        if critical is not None and not (math.isfinite(critical) and critical > 0):
            raise ValueError("t critical values must be finite and positive")
    samples = np.asarray(draws, dtype=float) if draws else np.empty((0, 2))
    if samples.shape != (len(draws), 2):
        raise ValueError("refits must have exactly an estimate and standard error")
    if not np.isfinite(samples).all() or np.any(samples[:, 1] <= 0):
        raise ValueError("all retained refits must be finite with positive standard errors")
    alpha = (1 - confidence) / 2
    normal = NormalDist()
    critical = normal.inv_cdf(1 - alpha)
    result: dict[str, list[float] | None] = dict.fromkeys(METHODS)
    result["normal"] = [estimate - critical * se, estimate + critical * se]
    if residual_t is not None:
        result["residual-t"] = [estimate - residual_t * se, estimate + residual_t * se]
    if satterthwaite_t is not None:
        result["satterthwaite-expected-information"] = [
            estimate - satterthwaite_t * se,
            estimate + satterthwaite_t * se,
        ]
    if requested and len(draws) >= math.ceil(0.95 * requested):
        values = samples[:, 0]
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            roots = (values - estimate) / samples[:, 1]
        if not np.isfinite(roots).all():
            raise ValueError("nonfinite studentized root")
        low, high = np.quantile(values, [alpha, 1 - alpha])
        result["percentile"] = [float(low), float(high)]
        result["basic"] = [float(2 * estimate - high), float(2 * estimate - low)]
        low, high = np.quantile(roots, [alpha, 1 - alpha])
        result["bootstrap-t"] = [float(estimate - high * se), float(estimate - low * se)]
        absolute = float(np.quantile(np.abs(roots), confidence))
        result["absolute-bootstrap-t"] = [estimate - absolute * se, estimate + absolute * se]
        # Require nominal tail support and do not clip a saturated bias correction.
        count = len(draws)
        fraction = float((np.sum(values < estimate) + 0.5 * np.sum(values == estimate)) / count)
        if (count + 1) * alpha >= 10 and 0 < fraction < 1:
            z0 = normal.inv_cdf(fraction)
            lower = normal.cdf(2 * z0 + normal.inv_cdf(alpha))
            upper = normal.cdf(2 * z0 + normal.inv_cdf(1 - alpha))
            resolution = 1 / (count + 1)
            if resolution <= lower < upper <= 1 - resolution:
                result["bias-corrected"] = np.quantile(values, [lower, upper]).tolist()
    if any(
        bounds is not None and not all(math.isfinite(value) for value in bounds)
        for bounds in result.values()
    ):
        raise ValueError("nonfinite interval endpoint")
    return result


def satterthwaite_df(
    design: Matrix, kernels: Sequence[Matrix], variances: Matrix
) -> Matrix | None:
    """Bounded interior-only expected-REML-information delta approximation.

    For each coefficient v = diag((X' V^-1 X)^-1), use
    df = 2 v^2 / (gradient(v)' I^-1 gradient(v)).
    I_ij = tr(P K_i P K_j)/2. Reject boundary or ill-conditioned cases.
    This is neither Kenward-Roger nor a qualified production approximation.
    """
    x = np.asarray(design, dtype=float)
    theta = np.asarray(variances, dtype=float)
    if x.ndim != 2:
        return None
    n, p = x.shape
    if not 0 < p < n <= 256 or not 1 <= len(kernels) <= 8:
        return None
    if theta.shape != (len(kernels),) or not np.isfinite(theta).all() or np.any(theta <= 0):
        return None
    if not np.isfinite(x).all() or any(
        k.shape != (n, n) or not np.isfinite(k).all() or not np.allclose(k, k.T)
        for k in kernels
    ):
        return None
    try:
        covariance = sum(
            (value * k for value, k in zip(theta, kernels, strict=True)), np.zeros((n, n))
        )
        np.linalg.cholesky(covariance)
        precision = np.linalg.solve(covariance, np.eye(n))
        wx = precision @ x
        normal_matrix = x.T @ wx
        normal_eigenvalues = np.linalg.eigvalsh(normal_matrix)
        if (
            normal_eigenvalues[0] <= 0
            or normal_eigenvalues[-1] / normal_eigenvalues[0] > 1e10
        ):
            return None
        fixed = np.linalg.solve(normal_matrix, np.eye(p))
        weights = wx @ fixed
        projection = precision - weights @ wx.T
        projection = (projection + projection.T) / 2
        products = np.stack([projection @ k for k in kernels])
        information = np.einsum("aij,bji->ab", products, products) / 2
        information = (information + information.T) / 2
        eigenvalues = np.linalg.eigvalsh(information)
        if eigenvalues[0] <= 0 or eigenvalues[-1] / eigenvalues[0] > 1e10:
            return None
        derivatives = np.stack([np.sum(weights * (k @ weights), axis=0) for k in kernels])
        variance_of_v = np.sum(derivatives * np.linalg.solve(information, derivatives), axis=0)
        if np.any(variance_of_v <= 0) or np.any(np.diag(fixed) <= 0):
            return None
        df = 2 * np.diag(fixed) ** 2 / variance_of_v
    except np.linalg.LinAlgError:
        return None
    return df if np.isfinite(df).all() and np.all(df > 0) else None
