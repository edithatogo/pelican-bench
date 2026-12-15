"""Fail-closed evaluation of judge-panel calibration observations."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from itertools import combinations, islice
from math import isfinite
from random import Random
from statistics import mean
from typing import Any, cast

from .coercion import parse_bool
from .io import canonical_json, content_hash
from .semantic import VerifiedCalibrationReceipt


def _probability(value: Any, *, field: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field} must be a finite probability within [0,1]")
    try:
        selected = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be a finite probability within [0,1]") from exc
    if not isfinite(selected) or not 0 <= selected <= 1:
        raise ValueError(f"{field} must be a finite probability within [0,1]")
    return selected


def evaluate_judge_panel(
    observations: Iterable[Mapping[str, Any]],
    policy: Mapping[str, Any],
    *,
    require_empirical: bool = False,
    verified_calibration: VerifiedCalibrationReceipt | None = None,
) -> dict[str, Any]:
    """Evaluate observed judges; only approved, hash-bound human evidence can qualify.

    A numeric agreement threshold is reported independently from empirical admission.
    Synthetic and unverified rows remain E2 even when all their thresholds pass.
    """
    rows = [dict(row) for row in observations]
    if not rows:
        raise ValueError("judge calibration observations cannot be empty")
    require_empirical = parse_bool(require_empirical, field="require_empirical")
    by_judge: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        judge_id = row["judge_id"]
        if not isinstance(judge_id, str) or not judge_id.strip():
            raise ValueError("judge_id must be a nonempty string")
        by_judge[judge_id].append(row)
    minimum = _probability(policy["minimum_human_agreement"], field="minimum_human_agreement")
    verified = bool(verified_calibration and verified_calibration.permits_observations(rows))
    judges: list[dict[str, Any]] = []
    for judge_id in sorted(by_judge):
        values = by_judge[judge_id]
        agreement = sum(
            _probability(row["human_agreement"], field="human_agreement") for row in values
        ) / len(values)
        # Parse every field before reducing, so a false early gate cannot hide a
        # malformed later value through short-circuit evaluation.
        positive_gates = [
            parse_bool(row[key], field=key)
            for row in values
            for key in ("schema_valid", "output_complete", "source_independent", "task_correct")
        ]
        leakage = [parse_bool(row["prompt_leakage"], field="prompt_leakage") for row in values]
        technical = all(positive_gates) and not any(leakage)
        threshold_met = agreement >= minimum
        empirical = verified and threshold_met
        judges.append(
            {
                "judge_id": judge_id,
                "observations": len(values),
                "mean_human_agreement": round(agreement, 6),
                "technical_gates_passed": technical,
                "human_agreement_threshold_met": threshold_met,
                "empirical_gate_passed": empirical,
                "qualified": technical and (empirical if require_empirical else True),
            }
        )
    panel_technical = all(item["technical_gates_passed"] for item in judges)
    panel_empirical = panel_technical and all(item["empirical_gate_passed"] for item in judges)
    fixture = any(
        marker in judge_id.casefold()
        for judge_id in by_judge
        for marker in ("fixture", "synthetic", "mock")
    )
    return {
        "schema_version": "1.1.0",
        "observation_count": len(rows),
        "observation_hash": content_hash(rows),
        "require_empirical": require_empirical,
        "judges": judges,
        "panel_technically_qualified": panel_technical,
        "panel_empirical_threshold_met": all(
            item["human_agreement_threshold_met"] for item in judges
        ),
        "panel_empirically_qualified": panel_empirical,
        "panel_qualified": all(item["qualified"] for item in judges),
        "evidence_context": (
            "empirical-human-calibration"
            if verified
            else "synthetic-fixture"
            if fixture
            else "unverified"
        ),
        "evidence_level": "E3" if panel_empirical else "E2",
        "empirical_release_claim_permitted": panel_empirical,
        "calibration_receipt_hash": (
            verified_calibration.receipt_hash if verified and verified_calibration else None
        ),
    }


def _identifier(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a nonempty string")
    return value


def _integer(value: Any, field: str, minimum: int, maximum: int | None = None) -> int:
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or value < minimum
        or (maximum is not None and value > maximum)
    ):
        raise ValueError(f"{field} must be an integer within [{minimum},{maximum}]")
    return value


def _object(value: Any, field: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} must be an object")
    return cast("Mapping[str, Any]", value)


def _object_list(value: Any, field: str, limit: int) -> list[Mapping[str, Any]]:
    if not isinstance(value, list):
        raise ValueError(f"{field} must be an object array with at most {limit} entries")
    values = cast("list[Any]", value)
    if len(values) > limit:
        raise ValueError(f"{field} must be an object array with at most {limit} entries")
    return [_object(item, field) for item in values]


def _roles(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ValueError("roles must be a nonempty array with at most 100 entries")
    values = cast("list[Any]", value)
    if not values or len(values) > 100:
        raise ValueError("roles must be a nonempty array with at most 100 entries")
    roles = tuple(_identifier(item, "role") for item in values)
    if len(set(roles)) != len(roles):
        raise ValueError("roles must be unique")
    return roles


def _paired_task_contrast(
    pairs: list[tuple[str, float]], *, samples: int, seed: int
) -> dict[str, Any]:
    by_task: dict[str, list[float]] = defaultdict(list)
    for task_id, difference in pairs:
        by_task[task_id].append(difference)
    task_means = [mean(by_task[key]) for key in sorted(by_task)]
    interval = None
    if len(task_means) >= 2:
        rng = Random(seed)  # nosec B311 - reproducible statistical resampling
        estimates = sorted(mean(rng.choices(task_means, k=len(task_means))) for _ in range(samples))
        interval = [estimates[int(0.025 * (samples - 1))], estimates[int(0.975 * (samples - 1))]]
    return {
        "matched_artifacts": len(pairs),
        "task_clusters": len(task_means),
        "mean_difference": mean(task_means) if task_means else None,
        "interval": interval,
        "interval_status": "available" if interval is not None else "insufficient-task-clusters",
    }


def _family_omissions(scores: list[dict[str, Any]], families: list[str]) -> list[dict[str, Any]]:
    by_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in scores:
        by_task[item["task_id"]].append(item)
    pair_count = sum(len(items) * (len(items) - 1) // 2 for items in by_task.values())
    output: list[dict[str, Any]] = []
    for omitted in families:
        retained = [family for family in families if family != omitted]
        reduced = {
            (item["task_id"], item["artifact_id"]): mean(
                item["by_family"][family] for family in retained
            )
            for item in scores
        }
        shifts = [
            {
                "task_id": item["task_id"],
                "artifact_id": item["artifact_id"],
                "difference": reduced[item["task_id"], item["artifact_id"]] - item["panel_mean"],
            }
            for item in scores
        ]
        reversals = ties = 0
        for items in by_task.values():
            for left, right in combinations(items, 2):
                before = left["panel_mean"] - right["panel_mean"]
                after = (
                    reduced[left["task_id"], left["artifact_id"]]
                    - reduced[right["task_id"], right["artifact_id"]]
                )
                reversals += before < 0 < after or after < 0 < before
                ties += (before == 0) != (after == 0)
        output.append(
            {
                "omitted_family": omitted,
                "remaining_families": retained,
                "score_shifts": shifts,
                "max_absolute_shift": max(
                    (abs(item["difference"]) for item in shifts), default=None
                ),
                "within_task_pairs": pair_count,
                "strict_rank_reversals": reversals,
                "tie_changes": ties,
                "rankings_unchanged": not (reversals or ties) if pair_count else None,
            }
        )
    return output


def _ordering_plan(manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    canaries: dict[str, Mapping[str, Any]] = {}
    for item in _object_list(manifest.get("canaries"), "canaries", 1_000):
        canary_id = _identifier(item.get("canary_id"), "canary_id")
        if canary_id in canaries:
            raise ValueError("canary identifiers must be unique")
        canaries[canary_id] = {
            "artifact_id": _identifier(item.get("artifact_id"), "artifact_id"),
            "task_id": _identifier(item.get("task_id"), "task_id"),
            "roles": _roles(item.get("applicable_roles")),
        }
    checks: list[dict[str, Any]] = []
    identifiers: set[str] = set()
    for item in _object_list(
        manifest.get("prespecified_ordering_checks"), "prespecified_ordering_checks", 1_000
    ):
        check_id = _identifier(item.get("check_id"), "check_id")
        if check_id in identifiers:
            raise ValueError("ordering check identifiers must be unique")
        identifiers.add(check_id)
        better = canaries.get(_identifier(item.get("better_canary_id"), "better_canary_id"))
        worse = canaries.get(_identifier(item.get("worse_canary_id"), "worse_canary_id"))
        if better is None or worse is None:
            raise ValueError("ordering checks must reference declared canary identifiers")
        if better["task_id"] != worse["task_id"] or better["artifact_id"] == worse["artifact_id"]:
            raise ValueError("ordering checks require different artifacts within the same task")
        checks.append(
            {
                "check_id": check_id,
                "task_id": better["task_id"],
                "better_artifact_id": better["artifact_id"],
                "worse_artifact_id": worse["artifact_id"],
                "roles": sorted(set(better["roles"]) & set(worse["roles"])),
            }
        )
    return checks


def _ordering_results(
    checks: list[dict[str, Any]],
    *,
    role: str,
    judges: list[str],
    observations: dict[tuple[str, str], dict[str, float]],
    scores: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    means = {(item["task_id"], item["artifact_id"]): item["panel_mean"] for item in scores}
    output: list[dict[str, Any]] = []
    for check in checks:
        if role not in check["roles"]:
            continue
        better = (check["task_id"], check["better_artifact_id"])
        worse = (check["task_id"], check["worse_artifact_id"])
        judge_checks: list[dict[str, Any]] = []
        for judge_id in judges:
            left = observations.get(better, {}).get(judge_id)
            right = observations.get(worse, {}).get(judge_id)
            margin = None if left is None or right is None else left - right
            judge_checks.append(
                {
                    "judge_id": judge_id,
                    "margin": margin,
                    "status": "unavailable"
                    if margin is None
                    else "passed"
                    if margin > 0
                    else "failed",
                }
            )
        statuses = {item["status"] for item in judge_checks}
        output.append(
            {
                "check_id": check["check_id"],
                "judge_checks": judge_checks,
                "panel_margin": means[better] - means[worse]
                if better in means and worse in means
                else None,
                "status": "unavailable"
                if "unavailable" in statuses
                else "failed"
                if "failed" in statuses
                else "passed",
            }
        )
    return output


def analyse_judge_sensitivity(
    observations: Iterable[Mapping[str, Any]],
    panel: Mapping[str, Any],
    canary_manifest: Mapping[str, Any],
    *,
    bootstrap_samples: int = 2_000,
    seed: int = 20260803,
) -> dict[str, Any]:
    """Describe matched judge scores without changing scoring or admitting evidence.

    Scores must be comparable probabilities/scaled scores with higher values better.
    Families are taken from the declared panel; roles and dimensions stay separate.
    Each complete artifact gets equal family weights, and each family equal judge
    weights. Paired contrasts average within tasks before resampling whole tasks.
    """
    bootstrap_samples = _integer(bootstrap_samples, "bootstrap_samples", 100, 20_000)
    seed = _integer(seed, "seed", 0)
    raw_rows = list(islice(observations, 20_001))
    if not raw_rows:
        raise ValueError("judge sensitivity observations cannot be empty")
    if len(raw_rows) > 20_000 or len(raw_rows) * bootstrap_samples > 20_000_000:
        raise ValueError("sensitivity exceeds its bounded observation/bootstrap work limit")
    rows = [dict(_object(row, "score observation")) for row in raw_rows]
    panel = _object(panel, "panel")
    canary_manifest = _object(canary_manifest, "canary manifest")
    metadata: dict[str, tuple[str, tuple[str, ...]]] = {}
    judges_by_role: dict[str, list[str]] = defaultdict(list)
    for item in _object_list(panel.get("judges"), "judges", 100):
        judge_id = _identifier(item.get("judge_id"), "judge_id")
        if judge_id in metadata:
            raise ValueError("panel judge identifiers must be unique")
        roles = _roles(item.get("roles"))
        metadata[judge_id] = (_identifier(item.get("family"), "family"), roles)
        for role in roles:
            judges_by_role[role].append(judge_id)
    grouped: dict[tuple[str, str], dict[tuple[str, str], dict[str, float]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    generator_families: dict[tuple[str, str], str | None] = {}
    revisions: dict[str, str] = {}
    for row in rows:
        judge_id = _identifier(row.get("judge_id"), "judge_id")
        if judge_id not in metadata:
            raise ValueError("score observations must reference a declared judge")
        revision = _identifier(row.get("judge_revision"), "judge_revision")
        if revisions.setdefault(judge_id, revision) != revision:
            raise ValueError("a sensitivity report must use one revision per judge")
        role = _identifier(row.get("role"), "role")
        if role not in metadata[judge_id][1]:
            raise ValueError("score observations must use a declared role for their judge")
        dimension = _identifier(row.get("dimension"), "dimension")
        artifact = (
            _identifier(row.get("task_id"), "task_id"),
            _identifier(row.get("artifact_id"), "artifact_id"),
        )
        generator = row.get("generator_family")
        if generator is not None:
            generator = _identifier(generator, "generator_family")
        if generator_families.setdefault(artifact, generator) != generator:
            raise ValueError("generator family must be consistent for each task/artifact")
        scores = grouped[role, dimension][artifact]
        if judge_id in scores:
            raise ValueError(
                "score observations must be unique per judge/role/dimension/task/artifact"
            )
        scores[judge_id] = _probability(row.get("score"), field="score")
    checks = _ordering_plan(canary_manifest)
    if len(grouped) * len(checks) * len(metadata) > 1_000_000:
        raise ValueError("sensitivity exceeds its bounded ordering comparison limit")
    strata: list[dict[str, Any]] = []
    remaining_rank_comparisons = 1_000_000
    for (role, dimension), values in sorted(grouped.items()):
        judges = sorted(judges_by_role[role])
        families = sorted({metadata[judge_id][0] for judge_id in judges})
        matched: list[dict[str, Any]] = []
        unmatched: list[dict[str, Any]] = []
        for (task_id, artifact_id), observed in sorted(values.items()):
            missing = sorted(set(judges) - set(observed))
            if missing:
                unmatched.append(
                    {"task_id": task_id, "artifact_id": artifact_id, "missing_judge_ids": missing}
                )
                continue
            by_family = {
                family: mean(
                    observed[judge_id] for judge_id in judges if metadata[judge_id][0] == family
                )
                for family in families
            }
            matched.append(
                {
                    "task_id": task_id,
                    "artifact_id": artifact_id,
                    "by_family": by_family,
                    "panel_mean": mean(by_family.values()),
                }
            )
        # ponytail: bounded pairwise audit; use rank algorithms for larger approved studies.
        task_counts = Counter(item["task_id"] for item in matched)
        remaining_rank_comparisons -= len(families) * sum(
            count * (count - 1) // 2 for count in task_counts.values()
        )
        if remaining_rank_comparisons < 0:
            raise ValueError("sensitivity exceeds its bounded within-task pair comparison limit")
        family_contrasts: list[dict[str, Any]] = []
        generator_contrasts: list[dict[str, Any]] = []
        eligible_generators = 0
        if len(families) >= 2:
            for family in families:
                pairs = [
                    (
                        item["task_id"],
                        item["by_family"][family]
                        - mean(
                            value for other, value in item["by_family"].items() if other != family
                        ),
                    )
                    for item in matched
                ]
                family_contrasts.append(
                    {
                        "family": family,
                        **_paired_task_contrast(pairs, samples=bootstrap_samples, seed=seed),
                    }
                )
                same_family = [
                    pair
                    for pair, item in zip(pairs, matched, strict=True)
                    if generator_families[item["task_id"], item["artifact_id"]] == family
                ]
                if same_family:
                    eligible_generators += len(same_family)
                    generator_contrasts.append(
                        {
                            "family": family,
                            **_paired_task_contrast(
                                same_family, samples=bootstrap_samples, seed=seed
                            ),
                        }
                    )
        ordering = _ordering_results(
            checks, role=role, judges=judges, observations=values, scores=matched
        )
        ordering_status = (
            "unavailable"
            if not ordering or any(item["status"] == "unavailable" for item in ordering)
            else "passed"
            if all(item["status"] == "passed" for item in ordering)
            else "failed"
        )
        strata.append(
            {
                "role": role,
                "dimension": dimension,
                "expected_judge_ids": judges,
                "families": families,
                "observed_artifacts": len(values),
                "matched_artifacts": len(matched),
                "unmatched_artifacts": unmatched,
                "scores": matched,
                "family_sensitivity_status": "insufficient-families"
                if len(families) < 2
                else "available"
                if matched
                else "unavailable",
                "family_contrasts": family_contrasts,
                "generator_family_contrasts": generator_contrasts,
                "generator_family_unavailable_artifacts": len(matched) - eligible_generators,
                "leave_one_family_out": _family_omissions(matched, families)
                if len(families) >= 2
                else [],
                "ordering_checks": ordering,
                "ordering_status": ordering_status,
                "ordering_passed": ordering_status == "passed",
            }
        )
    return {
        "schema_version": "1.0.0",
        "evidence_context": "diagnostic-only",
        "evidence_level": "E2",
        "empirical_release_claim_permitted": False,
        "production_eligible": False,
        "observation_count": len(rows),
        "observation_hash": content_hash(sorted(rows, key=canonical_json)),
        "panel_hash": content_hash(panel),
        "canary_manifest_hash": content_hash(canary_manifest),
        "method": {
            "score_direction": "higher-is-better",
            "aggregation": "equal-family/equal-judge-within-family/complete-panels-only",
            "comparisons": "within-task-artifact",
            "uncertainty": "paired-equal-task-percentile-bootstrap",
            "confidence_level": 0.95,
            "bootstrap_samples": bootstrap_samples,
            "seed": seed,
        },
        "unobserved_roles": sorted(set(judges_by_role) - {role for role, _ in grouped}),
        "strata": strata,
    }


__all__ = ["analyse_judge_sensitivity", "evaluate_judge_panel"]
