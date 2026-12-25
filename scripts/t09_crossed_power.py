#!/usr/bin/env python3
"""Advisory known-variance Gaussian crossed-design power, not fitted REML power."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import NormalDist
from typing import Any

import numpy as np

COMPONENTS = ("scenario", "artifact", "evaluator", "scenario-model", "evaluator-model", "residual")
CONTRASTS = ("mean-difference", "target-interaction-difference")
MAX_ROWS = 20000
OPTIONS = (("rotation", 1), ("overlap", 1), ("reserve-overlap", 1))
NORMAL = NormalDist()
CRITICAL = NORMAL.inv_cdf(0.975)


@dataclass(frozen=True)
class Design:
    rows: list
    weights: np.ndarray
    effect: np.ndarray
    groups: dict[str, np.ndarray]


def extend(rows: list, replicates: int) -> list:
    """Preserve the initial WP03 rows; cycle their within-prompt templates for additions."""
    if type(replicates) is not int or replicates not in (3, 5, 7):
        raise ValueError("replicates must be 3, 5 or 7")
    if not rows or len(rows) != len(set(rows)):
        raise ValueError("duplicate or empty initial assignment")
    if any(not 1 <= a.replicate <= 3 for a, _, _ in rows):
        raise ValueError("expected initial three-replicate assignments")
    result = list(rows)
    for rep in range(4, replicates + 1):
        for a, family, evaluator in rows:
            if a.replicate == (rep - 1) % 3 + 1:
                result.append(
                    (
                        replace(
                            a, identity=f"advisory-extension:{a.identity}:{rep}", replicate=rep
                        ),
                        family,
                        evaluator,
                    )
                )
    if len(result) > MAX_ROWS or len(result) != len(set(result)):
        raise ValueError("extended assignment exceeds bound or duplicates identities")
    return sorted(result)


def _codes(values: list) -> np.ndarray:
    lookup = {value: i for i, value in enumerate(sorted(set(values)))}
    return np.asarray([lookup[v] for v in values], dtype=np.int64)


def prepare(rows: list, models: tuple[str, str], contrast: str, replicates: int) -> Design:
    """Equal cells, artifacts, families, and evaluators within artifact/family."""
    if contrast not in CONTRASTS or len(models) != 2 or models[0] == models[1]:
        raise ValueError("explicit two-model contrast required")
    if type(replicates) is not int or replicates not in (3, 5, 7):
        raise ValueError("invalid replicate option")
    if not 1 <= len(rows) <= MAX_ROWS or len(rows) != len(set(rows)):
        raise ValueError("invalid or duplicate assignment")
    rows = sorted(row for row in rows if row[0].model in models)
    if {a.model for a, _, _ in rows} != set(models):
        raise ValueError("missing model")
    artifacts = {}
    evaluators = {}
    families = defaultdict(set)
    counts = Counter()
    cells = defaultdict(set)
    scenarios = {}
    interfaces = {}
    for a, f, e in rows:
        if artifacts.setdefault(a.identity, a) != a or evaluators.setdefault(e, f) != f:
            raise ValueError("inconsistent artifact or evaluator identity")
        if scenarios.setdefault((a.animal, a.object), a.scenario) != a.scenario:
            raise ValueError("inconsistent scenario identity")
        if interfaces.setdefault(a.object, a.interface) != a.interface:
            raise ValueError("inconsistent interface")
        families[a.identity].add(f)
        counts[a.identity, f] += 1
        cells[a.model, a.animal, a.object, a.prompt].add((a.replicate, a.identity))
    animals = sorted({a.animal for a in artifacts.values()})
    objects = sorted({a.object for a in artifacts.values()})
    prompts = sorted({a.prompt for a in artifacts.values()})
    if len(animals) < 2 or len(objects) < 2 or len(prompts) != 2:
        raise ValueError("factorial animals, objects and two prompts required")
    if len(set(scenarios.values())) != len(scenarios):
        raise ValueError("scenario reused across cells")
    expected = {(m, a, o, p) for m in models for a in animals for o in objects for p in prompts}
    if set(cells) != expected:
        raise ValueError("missing factorial cell")
    if any(sorted(r for r, _ in v) != list(range(1, replicates + 1)) for v in cells.values()):
        raise ValueError("missing or duplicate replicate")
    family_sets = {frozenset(v) for v in families.values()}
    if len(family_sets) != 1 or len(next(iter(family_sets))) < 2:
        raise ValueError("each artifact requires the same complete family set")
    if contrast == CONTRASTS[1] and ("pelican" not in animals or "bicycle" not in objects):
        raise ValueError("target absent")
    weights, effects = [], []
    for a, f, _ in rows:
        if contrast == CONTRASTS[0]:
            coefficient = 1 / (len(animals) * len(objects))
            effect = a.model == models[0]
        else:
            coefficient = (1 if a.animal == "pelican" else -1 / (len(animals) - 1)) * (
                1 if a.object == "bicycle" else -1 / (len(objects) - 1)
            )
            effect = a.model == models[0] and a.animal == "pelican" and a.object == "bicycle"
        sign = 1 if a.model == models[0] else -1
        denominator = len(prompts) * replicates * len(families[a.identity]) * counts[a.identity, f]
        weights.append(sign * coefficient / denominator)
        effects.append(float(effect))
    groups = {
        "scenario": _codes([a.scenario for a, _, _ in rows]),
        "artifact": _codes([a.identity for a, _, _ in rows]),
        "evaluator": _codes([e for _, _, e in rows]),
        "scenario-model": _codes([(a.scenario, a.model) for a, _, _ in rows]),
        "evaluator-model": _codes([(e, a.model) for a, _, e in rows]),
        "residual": np.arange(len(rows), dtype=np.int64),
    }
    return Design(rows, np.asarray(weights), np.asarray(effects), groups)


def _number(value: Any, low: float, high: float) -> float:
    if type(value) not in (int, float) or not low <= value <= high or not math.isfinite(value):
        raise ValueError("invalid numerical sensitivity assumption")
    return float(value)


def null_variance(design: Design, scenario: dict) -> dict[str, float]:
    """Exact null variance with independent artifact-level structural-zero failures."""
    if set(scenario) != {"baseline", "failure_probability", "sd"} or set(scenario["sd"]) != set(
        COMPONENTS
    ):
        raise ValueError("explicit baseline, failure and all component SDs required")
    baseline = _number(scenario["baseline"], 0, 1)
    failure = _number(scenario["failure_probability"], 0, 1)
    if failure == 1:
        raise ValueError("all failed generations supply no inferential variation")
    q = 1 - failure
    w = design.weights
    a = design.groups["artifact"]
    values = {}
    for name, group in design.groups.items():
        sd = _number(scenario["sd"][name], 0, 10)
        marginal = np.bincount(group, weights=w)
        pair = _codes(list(zip(a.tolist(), group.tolist(), strict=True)))
        within = np.bincount(pair, weights=w)
        values[name] = float(
            sd**2 * (q**2 * (marginal @ marginal) + q * failure * (within @ within))
        )
    artifact_weights = np.bincount(a, weights=w)
    values["failure-baseline"] = float(
        q * failure * baseline**2 * (artifact_weights @ artifact_weights)
    )
    values["total"] = math.fsum(values.values())
    if not math.isfinite(values["total"]) or values["total"] <= 0:
        raise ValueError("null variance must be positive")
    return values


def _rate(count: int, draws: int) -> dict:
    p = count / draws
    z2 = CRITICAL**2
    center = (p + z2 / (2 * draws)) / (1 + z2 / draws)
    half = CRITICAL * math.sqrt(p * (1 - p) / draws + z2 / (4 * draws**2)) / (1 + z2 / draws)
    return {
        "rejections": count,
        "rejection_rate": p,
        "wilson95": [max(0.0, center - half), min(1.0, center + half)],
    }


def simulate(
    design: Design, scenario: dict, effects: list[float], *, draws: int, seed: int
) -> dict:
    """Paired null/alternative Monte Carlo; all requested outer draws retained."""
    if type(draws) is not int or not 100 <= draws <= 10000 or draws * len(design.rows) > 50_000_000:
        raise ValueError("simulation work outside bound")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("invalid seed")
    if not 1 <= len(effects) <= 16 or len(set(effects)) != len(effects):
        raise ValueError("effects must be distinct and bounded")
    effects = [_number(e, 0, 1) for e in effects]
    variance = null_variance(design, scenario)
    failure = scenario["failure_probability"]
    se = math.sqrt(variance["total"])
    rng = np.random.Generator(np.random.PCG64(seed))
    artifact = design.groups["artifact"]
    n_artifacts = int(artifact.max()) + 1
    null_parts, sensitivity_parts = [], []
    failed = 0
    for start in range(0, draws, 32):
        size = min(32, draws - start)
        successes = rng.random((size, n_artifacts)) >= failure
        failed += int((~successes).sum())
        mask = successes[:, artifact]
        noise = np.full((size, len(design.rows)), scenario["baseline"])
        for name, group in design.groups.items():
            noise += rng.normal(0, scenario["sd"][name], (size, int(group.max()) + 1))[:, group]
        null_parts.extend((noise * mask) @ design.weights)
        sensitivity_parts.extend(mask @ (design.weights * design.effect))
    null = np.asarray(null_parts)
    sensitivity = np.asarray(sensitivity_parts)
    cutoff = CRITICAL * se
    null_result = _rate(int(np.sum(np.abs(null) > cutoff)), draws)
    result = []
    for effect in effects:
        estimates = null + effect * sensitivity
        rate = _rate(int(np.sum(np.abs(estimates) > cutoff)), draws)
        exact = None
        if failure == 0:
            shift = effect / se
            exact = NORMAL.cdf(-CRITICAL - shift) + 1 - NORMAL.cdf(CRITICAL - shift)
        result.append(
            {
                "effect_if_successful": effect,
                "marginal_effect": (1 - failure) * effect,
                "power": rate["rejection_rate"],
                "rejections": rate["rejections"],
                "wilson95": rate["wilson95"],
                "mean_estimate": float(estimates.mean()),
                "exact_gaussian_power": exact,
            }
        )
    return {
        "requested": draws,
        "seed": seed,
        "planned_artifacts_per_draw": n_artifacts,
        "planned_ratings_per_draw": len(design.rows),
        "retained_failed_artifacts": failed,
        "null_variance_components": variance,
        "null_standard_error": se,
        "null_empirical_sd": float(null.std(ddof=1)),
        "null": null_result,
        "effects": result,
        "decision_eligible": False,
        "confirmatory_eligible": False,
    }


def assignment_digest(rows: list) -> str:
    payload = [[a.identity, family, evaluator] for a, family, evaluator in sorted(rows)]
    return hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()


def campaign(
    artifacts: list, judges: dict, models: tuple[str, str], assumptions: dict, assign
) -> dict:
    """Evaluate role-specific WP03 designs, preserving initial assignments."""
    keys = {
        "schema_version",
        "status",
        "models",
        "draws",
        "seed",
        "effects",
        "scenarios",
        "target_power",
    }
    if (
        set(assumptions) != keys
        or assumptions["schema_version"] != "pelicanbench.t09-crossed-power-plan.v1"
        or assumptions["status"] != "advisory-assumptions-only"
        or tuple(assumptions["models"]) != models
    ):
        raise ValueError("invalid advisory power plan")
    target = _number(assumptions["target_power"], 0.5, 0.99)
    if not 1 <= len(assumptions["scenarios"]) <= 4:
        raise ValueError("bounded scenario grid required")
    if type(assumptions["seed"]) is not int or not 0 <= assumptions["seed"] < 2**32:
        raise ValueError("invalid campaign seed")
    if type(assumptions["draws"]) is not int or not 100 <= assumptions["draws"] <= 2000:
        raise ValueError("bounded campaign draws required")
    reports = []
    seeds = set()
    for role in ("blind-open-set", "prompt-aware-atomic"):
        panel = {j["family"]: j["judge_id"] for j in judges["judges"] if role in j["roles"]}
        for mode, overlap in OPTIONS:
            initial = assign(artifacts, panel, mode=mode, overlap=overlap)
            for replicates in (3, 5, 7):
                rows = extend(initial, replicates)
                commitment = assignment_digest(rows)
                for contrast in CONTRASTS:
                    design = prepare(rows, models, contrast, replicates)
                    for name, scenario in sorted(assumptions["scenarios"].items()):
                        identity = [assumptions["seed"], role, mode, replicates, contrast, name]
                        seed = int.from_bytes(
                            hashlib.sha256(json.dumps(identity).encode()).digest()[:4], "big"
                        )
                        if seed in seeds:
                            raise ValueError("simulation seed collision")
                        seeds.add(seed)
                        result = simulate(
                            design,
                            scenario,
                            assumptions["effects"],
                            draws=assumptions["draws"],
                            seed=seed,
                        )
                        # Descriptive screen only; never a replicate-policy decision.
                        size_inflated = result["null"]["wilson95"][0] > 0.05
                        candidates = [
                            e["effect_if_successful"]
                            for e in result["effects"]
                            if e["wilson95"][0] >= target
                        ]
                        reports.append(
                            {
                                "role": role,
                                "allocation": mode,
                                "replicates": replicates,
                                "contrast": contrast,
                                "scenario": name,
                                "all_model_ratings": len(rows),
                                "all_model_artifacts": len({a.identity for a, _, _ in rows}),
                                "assignment_sha256": commitment,
                                "existing_native_row_bound_met": len(rows) <= 8192,
                                "null_size_inflation_detected": size_inflated,
                                "smallest_grid_effect_meeting_target": (
                                    min(candidates) if candidates and not size_inflated else None
                                ),
                                "result": result,
                            }
                        )
    return {
        "schema_version": "pelicanbench.t09-crossed-power-report.v1",
        "scope": "known-variance Gaussian identity planning; not refitted REML or binary/ordinal inference",
        "models": list(models),
        "assumptions": assumptions,
        "reports": reports,
        "empirical_inputs_admitted": False,
        "decision_eligible": False,
        "prospective_power_qualified": False,
        "confirmatory_eligible": False,
    }


def main() -> int:
    import t09_evaluator_design as allocation

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("power output must be new")
    source_digest = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    root = Path(__file__).resolve().parents[1]
    allocation_path = root / "scripts/t09_evaluator_design.py"
    if Path(allocation.__file__).resolve() != allocation_path.resolve():
        raise ValueError("allocation source differs from selected checkout")
    allocation_digest = hashlib.sha256(allocation_path.read_bytes()).hexdigest()
    artifacts, judges, _ = allocation.load_frozen(root)
    plan_bytes = args.plan.read_bytes()
    plan = json.loads(plan_bytes)
    report = campaign(artifacts, judges, tuple(plan["models"]), plan, allocation.assign)
    if (
        allocation_digest != hashlib.sha256(allocation_path.read_bytes()).hexdigest()
        or source_digest != hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        or plan_bytes != args.plan.read_bytes()
    ):
        raise ValueError("source or plan changed during execution")
    report["frozen_input_sha256"] = allocation.ANCHORS
    report["primary_projection_sha256"] = allocation.PROJECTION_SHA256
    report["source_sha256"] = source_digest
    report["allocation_source_sha256"] = allocation_digest
    report["plan_sha256"] = hashlib.sha256(plan_bytes).hexdigest()
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
