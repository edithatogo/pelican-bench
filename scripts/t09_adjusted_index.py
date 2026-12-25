#!/usr/bin/env python3
"""Advisory finite-panel Pelicanmaxxing contrast, separate from frozen scoring."""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev
from typing import Any

INPUT_VERSION = "pelicanbench.t09-adjusted-index-input.v1"
OUTPUT_VERSION = "pelicanbench.t09-adjusted-index-report.v1"
CONTEXT_KEYS = {"model_id", "outcome_id", "task_panel", "condition_id", "wave_id", "aggregation_id"}
PLAN_KEYS = {
    "schema_version",
    "context",
    "target",
    "animals",
    "objects",
    "prompts",
    "blocks",
    "independent_blocks_assumed",
    "artifacts",
}
MAX_ARTIFACTS = 8192
MAX_INPUT_BYTES = 8 * 1024 * 1024
MIN_BLOCKS = 8  # Advisory descriptive interval guard, not a qualified coverage criterion.


def _identifier(value: Any) -> bool:
    return isinstance(value, str) and 0 < len(value) <= 256 and bool(value.strip())


def _levels(value: Any, label: str, minimum: int, maximum: int) -> tuple[str, ...]:
    if (
        not isinstance(value, list)
        or not minimum <= len(value) <= maximum
        or not all(_identifier(item) for item in value)
        or len(set(value)) != len(value)
    ):
        raise ValueError(f"invalid or duplicate {label} levels")
    return tuple(sorted(value))


def _digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(payload).hexdigest()


def _interval(values: list[float], *, independence: bool, draws: int, seed: int) -> dict[str, Any]:
    result: dict[str, Any] = {
        "method": "whole-complete-block-percentile-bootstrap",
        "qualified": False,
        "independence_assumed_not_verified": independence,
        "blocks": len(values),
        "requested_draws": draws,
        "actual_draws": 0,
        "standard_error": None,
        "interval": None,
        "status": "unavailable",
    }
    if not independence:
        result["status"] = "independence-not-declared"
    elif len(values) < MIN_BLOCKS:
        result["status"] = "insufficient-independent-blocks"
    elif math.isclose(min(values), max(values), rel_tol=0, abs_tol=1e-12):
        result["status"] = "no-observed-block-dispersion"
    elif not draws:
        result["status"] = "bootstrap-not-requested"
    else:
        rng = random.Random(seed)  # nosec B311 - deterministic statistical resampling.
        samples = sorted(mean(rng.choices(values, k=len(values))) for _ in range(draws))
        low = samples[math.floor(0.025 * (draws - 1))]
        high = samples[math.ceil(0.975 * (draws - 1))]
        result["actual_draws"] = draws
        if not math.isclose(low, high, rel_tol=0, abs_tol=1e-12):
            result.update(
                interval=[low, high],
                standard_error=stdev(values) / math.sqrt(len(values)),
                status="descriptive-only",
            )
        else:
            result["status"] = "degenerate-bootstrap-interval"
    return result


def adjusted_index(
    plan: dict[str, Any],
    scores: dict[str, float | None],
    *,
    bootstrap_samples: int = 999,
    seed: int = 0,
) -> dict[str, Any]:
    """One context, declared complete blocks, equally weighted cells, no imputation.

    The caller supplies one preaggregated score per planned generation. Artifact
    identity, plan provenance and block independence must be established upstream.
    """
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be an unsigned 32-bit integer")
    if type(bootstrap_samples) is not int or not (
        bootstrap_samples == 0 or 199 <= bootstrap_samples <= 1999
    ):
        raise ValueError("bootstrap samples must be zero or 199..1999")
    if (
        not isinstance(plan, dict)
        or set(plan) != PLAN_KEYS
        or plan["schema_version"] != INPUT_VERSION
    ):
        raise ValueError("invalid adjusted-index plan schema")
    context = plan["context"]
    if (
        not isinstance(context, dict)
        or set(context) != CONTEXT_KEYS
        or not all(_identifier(value) for value in context.values())
    ):
        raise ValueError("one explicitly identified analysis context required")
    animals = _levels(plan["animals"], "animal", 2, 32)
    prompts = _levels(plan["prompts"], "prompt", 1, 16)
    blocks = _levels(plan["blocks"], "block", 1, 64)
    objects = plan["objects"]
    if (
        not isinstance(objects, dict)
        or not 2 <= len(objects) <= 32
        or not all(
            _identifier(obj)
            and isinstance(pair, list)
            and len(pair) == 2
            and all(_identifier(value) for value in pair)
            for obj, pair in objects.items()
        )
    ):
        raise ValueError("each declared object requires one interface and relation")
    target = plan["target"]
    if not isinstance(target, list) or len(target) != 2 or not all(_identifier(v) for v in target):
        raise ValueError("target must identify an animal and object")
    animal, obj = target
    if animal not in animals or obj not in objects:
        raise ValueError("target absent from declared panel")
    independence = plan["independent_blocks_assumed"]
    if type(independence) is not bool:
        raise ValueError("block independence must be declared as a boolean")
    artifacts = plan["artifacts"]
    if (
        not isinstance(artifacts, dict)
        or not 1 <= len(artifacts) <= MAX_ARTIFACTS
        or not all(_identifier(identity) for identity in artifacts)
    ):
        raise ValueError("planned artifact inventory outside bounds")
    if not isinstance(scores, dict) or not scores.keys() <= artifacts.keys():
        raise ValueError("unplanned score identity")
    if len(blocks) * len(prompts) * len(animals) * len(objects) > MAX_ARTIFACTS:
        raise ValueError("declared factorial panel exceeds artifact bound")
    required = set(itertools.product(blocks, prompts, animals, sorted(objects)))
    cells: dict[tuple[str, ...], list[float]] = defaultdict(list)
    seen = set()
    absent = null = 0
    for identity, cell in sorted(artifacts.items()):
        if (
            not isinstance(cell, list)
            or len(cell) != 4
            or not all(_identifier(value) for value in cell)
            or tuple(cell) not in required
        ):
            raise ValueError("invalid planned artifact or factorial cell")
        key = tuple(cell)
        seen.add(key)
        if identity not in scores:
            absent += 1
        elif scores[identity] is None:
            null += 1
        else:
            score = scores[identity]
            if type(score) not in (float, int) or not 0 <= score <= 1 or not math.isfinite(score):
                raise ValueError("score must be finite and within [0,1]")
            cells[key].append(float(score))
    if seen != required:
        raise ValueError("planned artifacts must cover the complete factorial panel")
    other_animals = [a for a in animals if a != animal]
    comparisons = {
        "all-other-objects": [o for o in sorted(objects) if o != obj],
        "same-interface-and-relation": [
            o for o in sorted(objects) if o != obj and objects[o] == objects[obj]
        ],
    }
    contrasts = {}
    means = {key: mean(values) for key, values in cells.items()}
    for label, others in comparisons.items():
        result: dict[str, Any] = {
            "comparison_animals": other_animals,
            "comparison_objects": others,
            "estimate": None,
            "block_estimates": {},
            "status": "incomplete-outcomes" if absent or null else "no-comparator",
            "uncertainty": _interval(
                [], independence=independence, draws=bootstrap_samples, seed=seed
            )
            | {"status": "point-estimate-unavailable"},
        }
        if others and not (absent or null):
            block_values = {}
            for block in blocks:
                prompt_values = []
                for prompt in prompts:
                    prompt_values.append(
                        means[block, prompt, animal, obj]
                        - mean(means[block, prompt, animal, o] for o in others)
                        - mean(means[block, prompt, a, obj] for a in other_animals)
                        + mean(means[block, prompt, a, o] for a in other_animals for o in others)
                    )
                block_values[block] = mean(prompt_values)
            values = list(block_values.values())
            result.update(
                estimate=mean(values),
                block_estimates=block_values,
                status="advisory-point-estimate",
                uncertainty=_interval(
                    values, independence=independence, draws=bootstrap_samples, seed=seed
                ),
            )
        contrasts[label] = result
    return {
        "schema_version": OUTPUT_VERSION,
        "method": "equal-cell-target-versus-comparator-difference-of-differences",
        "context": context,
        "target": target,
        "plan_sha256": _digest(plan),
        "scores_sha256": _digest(scores),
        "status": "incomplete-outcomes" if absent or null else "advisory-point-estimates",
        "denominator": {
            "planned": len(artifacts),
            "observed": len(artifacts) - absent - null,
            "absent": absent,
            "null": null,
        },
        "weighting": "equal blocks, prompts, animal/object cells; equal artifacts within each cell",
        "seed": seed,
        "bootstrap_samples": bootstrap_samples,
        "contrasts": contrasts,
        "confirmatory_eligible": False,
        "uncertainty_coverage_qualified": False,
        "empirical_release_claim_permitted": False,
        "score_compatibility": "bridge-required-before-normative-adoption",
    }


def read_json(path: Path) -> Any:
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = {}
        for name, value in pairs:
            if name in result:
                raise ValueError("duplicate JSON key")
            result[name] = value
        return result

    with path.open("rb") as handle:
        data = handle.read(MAX_INPUT_BYTES + 1)
    if len(data) > MAX_INPUT_BYTES:
        raise ValueError("input exceeds byte bound")
    return json.loads(data, object_pairs_hook=unique)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap-samples", type=int, default=999)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    report = adjusted_index(
        read_json(args.plan),
        read_json(args.scores),
        bootstrap_samples=args.bootstrap_samples,
        seed=args.seed,
    )
    report["source_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    return 0 if report["status"] == "advisory-point-estimates" else 1


if __name__ == "__main__":
    raise SystemExit(main())
