"""Restricted, non-promotional analysis of the existing staged T07 exchange.

Collection, admission and empirical promotion remain separate decisions. This
module resolves identities only after the existing return validator succeeds.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import asdict
from itertools import islice
from pathlib import Path
from typing import Any

from .calibration_effects import analyse_calibration_effects
from .human_eval import PairwiseVote, fit_bradley_terry, inter_rater_agreement
from .human_study import analyse_calibration_responses
from .human_study_exchange import _hash, _object, _text, validate_human_calibration_returns
from .io import canonical_json, content_hash, read_json
from .judge_calibration import _integer, _paired_task_contrast, analyse_judge_sensitivity
from .models import BenchmarkTask
from .semantic import calibration_error, questions_for_task

VERSION = "pelicanbench.t07-analysis.v1"
CRITERIA = ("animal_rating_1_to_5", "object_rating_1_to_5", "interaction_rating_1_to_5")
CONTEXT_FIELDS = {
    "artifact_id",
    "task_id",
    "model_id",
    "animal",
    "mobile_object",
    "interface_class",
    "prompt_formulation",
    "scenario_id",
    "replicate",
    "task_panel",
    "condition_id",
    "wave_id",
}


def _rows(
    values: Iterable[Mapping[str, Any]], field: str, limit: int = 20_000
) -> list[dict[str, Any]]:
    rows = list(islice(values, limit + 1))
    if len(rows) > limit:
        raise ValueError(f"{field} exceeds its {limit}-row bound")
    return [_object(row, field) for row in rows]


def _alias(kind: str, value: str) -> str:
    # Opaque analytical labels are not a claim of anonymisation; outputs stay private.
    return kind + "-" + content_hash([kind, value]).split(":")[1][:24]


def opaque_source_ids(value: Any) -> Any:
    """Keep source task/artifact labels out of derived reports, retaining input hashes."""
    if isinstance(value, list):
        return [opaque_source_ids(item) for item in value]
    if isinstance(value, dict):
        return {
            key: _alias("task" if key == "task_id" else "artifact", item)
            if key in {"task_id", "artifact_id", "better_artifact_id", "worse_artifact_id"}
            and isinstance(item, str)
            else opaque_source_ids(item)
            for key, item in value.items()
        }
    return value


def _summary(pairs: list[tuple[str, float]], samples: int, seed: int) -> dict[str, Any]:
    result = _paired_task_contrast(pairs, samples=samples, seed=seed)
    result["estimate"] = result.pop("mean_difference")
    result["observations"] = result.pop("matched_artifacts")
    return result


def _pairwise(
    rows: list[tuple[dict[str, Any], dict[str, Any]]],
    candidates: dict[str, Any],
    samples: int,
    seed: int,
) -> list[dict[str, Any]]:
    strata: dict[tuple[str, str], list[PairwiseVote]] = defaultdict(list)
    for row, assignment in rows:
        if row["stage"] != "pairwise-preference" or assignment["repeat_of"]:
            continue
        left, right = assignment["source_artifact_ids"]
        # Task plus artifact preserves repeated generations; model ranking is derived separately.
        winner = row["response"]["pairwise_winner"].upper()
        vote = PairwiseVote(
            assignment["source_task_id"],
            left,
            right,
            left if winner == "A" else right if winner == "B" else "tie",
            row["rater_hash"],
            assignment["criterion"],
        )
        strata[row["panel"], assignment["criterion"]].append(vote)
    output = []
    for (panel, criterion), votes in sorted(strata.items()):
        votes.sort(
            key=lambda value: (value.task_id, value.left_id, value.right_id, value.rater_hash)
        )
        model_votes = []
        edges: dict[str, set[str]] = defaultdict(set)
        contrasts: dict[tuple[str, str], list[tuple[str, float]]] = defaultdict(list)
        for vote in votes:
            left = _alias("model", candidates[vote.left_id]["model_id"])
            right = _alias("model", candidates[vote.right_id]["model_id"])
            winner = (
                left
                if vote.winner == vote.left_id
                else right
                if vote.winner == vote.right_id
                else "tie"
            )
            pair = (min(left, right), max(left, right))
            model_votes.append(
                PairwiseVote(vote.task_id, pair[0], pair[1], winner, vote.rater_hash, criterion)
            )
            edges[left].add(right)
            edges[right].add(left)
            contrasts[pair].append(
                (vote.task_id, 0.5 if winner == "tie" else float(winner == pair[0]))
            )
        reached: set[str] = set()
        pending = [min(edges)]
        while pending:
            node = pending.pop()
            if node not in reached:
                reached.add(node)
                pending.extend(edges[node] - reached)
        connected = len(reached) == len(edges)
        try:
            agreement: dict[str, Any] = {
                "status": "available",
                **asdict(inter_rater_agreement(votes)),
            }
        except ValueError as error:
            agreement = {"status": "unavailable", "reason": str(error)}
        output.append(
            {
                "panel": panel,
                "criterion": criterion,
                "votes": len(votes),
                "ties": sum(vote.winner == "tie" for vote in votes),
                "comparison_graph_connected": connected,
                "bradley_terry": fit_bradley_terry(model_votes) if connected else None,
                "ranking_status": "regularised-point-estimate"
                if connected
                else "unavailable-disconnected-graph",
                "agreement": agreement,
                "preference_intervals": [
                    {"left": pair[0], "right": pair[1], **_summary(values, samples, seed)}
                    for pair, values in sorted(contrasts.items())
                ],
            }
        )
    return output


def _atomic(
    scores: list[dict[str, Any]],
    outcomes: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    artifacts: dict[str, Any],
    candidates: dict[str, Any],
    samples: int,
    seed: int,
) -> dict[str, Any]:
    catalogue = {}
    for raw in tasks:
        task = BenchmarkTask.model_validate(raw)
        if task.task_id in catalogue:
            raise ValueError("atomic tasks must have unique task identifiers")
        prepared = [
            item
            for identifier, item in artifacts.items()
            if identifier in candidates and item["task_id"] == task.task_id
        ]
        if not prepared or any(
            task.prompt != item["prompt"]
            or task.scenario_id != candidates[item["artifact_id"]]["scenario_id"]
            for item in prepared
        ):
            raise ValueError("atomic task prompt/scenario conflicts with the prepared design")
        questions = questions_for_task(task)
        catalogue[task.task_id] = (
            content_hash([asdict(question) for question in questions]),
            {question.question_id for question in questions},
        )
    labels = {}
    required = {
        "task_id",
        "artifact_id",
        "question_id",
        "render_hash",
        "question_set_hash",
        "outcome",
        "adjudication_id",
    }
    for label in outcomes:
        if (
            set(label) != required
            or type(label["outcome"]) is not int
            or label["outcome"] not in (0, 1)
        ):
            raise ValueError(
                "atomic outcomes require the exact schema and an explicit binary outcome"
            )
        _text(label["adjudication_id"], "adjudication_id")
        key = tuple(
            _text(label[field], field) for field in ("task_id", "artifact_id", "question_id")
        )
        if key in labels:
            raise ValueError("duplicate adjudicated atomic outcome")
        artifact = artifacts.get(key[1])
        if (
            artifact is None
            or artifact["task_id"] != key[0]
            or artifact["sha256"] != label["render_hash"]
        ):
            raise ValueError("atomic outcome does not match the prepared task/render")
        question_set = catalogue.get(key[0])
        if (
            question_set is None
            or question_set[0] != label["question_set_hash"]
            or key[2] not in question_set[1]
        ):
            raise ValueError("atomic outcome requires the exact versioned task/question catalogue")
        labels[key] = label
    grouped: dict[tuple[str, str], list[tuple[dict[str, Any], int]]] = defaultdict(list)
    unmatched = 0
    used = set()
    for row in scores:
        if row["role"] != "prompt-aware-atomic":
            continue
        key = row["task_id"], row["artifact_id"], row["dimension"]
        label = labels.get(key)
        if label is None:
            unmatched += 1
            continue
        if (
            row["question_set_hash"] != label["question_set_hash"]
            or row["render_hash"] != label["render_hash"]
        ):
            raise ValueError("judge/atomic outcome question or render binding differs")
        used.add(key)
        grouped[row["judge_id"], row["judge_revision"]].append((row, label["outcome"]))
    return {
        "status": "available" if grouped else "unavailable-explicit-atomic-outcomes-required",
        "adjudicated_outcomes": len(labels),
        "unmatched_predictions": unmatched,
        "unused_outcomes": len(labels.keys() - used),
        "judges": [
            {
                "judge_id": judge,
                "judge_revision": revision,
                "brier": _summary(
                    [(row["task_id"], (row["score"] - outcome) ** 2) for row, outcome in values],
                    samples,
                    seed,
                ),
                "expected_calibration_error": calibration_error(
                    [row["score"] for row, _ in values], [outcome for _, outcome in values]
                ),
                "ece_bins": 10,
                "ece_uncertainty": "not-estimated",
            }
            for (judge, revision), values in sorted(grouped.items())
        ],
        "limitations": [
            "No ordinal-to-binary conversion or text-derived atomic labels.",
            "Brier intervals resample whole tasks, conditional on the admitted adjudication.",
            "ECE is an observation-weighted descriptive point estimate.",
        ],
    }


def _effects(
    bound: list[tuple[dict[str, Any], dict[str, Any]]],
    scores: list[dict[str, Any]],
    contexts: list[dict[str, Any]],
    candidates: dict[str, Any],
    panel: Mapping[str, Any],
    draws: int,
    seed: int,
) -> dict[str, Any]:
    if not contexts:
        return {"status": "unavailable", "reason": "explicit-artifact-design-context-required"}
    by_artifact = {}
    for context in contexts:
        if set(context) != CONTEXT_FIELDS:
            raise ValueError(
                "artifact context must use the existing crossed-observation design fields"
            )
        identifier = _text(context["artifact_id"], "artifact_id")
        if identifier in by_artifact or identifier not in candidates:
            raise ValueError(
                "artifact context identity is duplicate or outside the prepared design"
            )
        candidate = candidates[identifier]
        if any(context[key] != candidate[key] for key in ("task_id", "model_id", "scenario_id")):
            raise ValueError("artifact context conflicts with the prepared design")
        by_artifact[identifier] = context
    if set(by_artifact) != set(candidates):
        return {
            "status": "unavailable",
            "reason": "incomplete-artifact-design-context",
            "missing_artifacts": len(set(candidates) - set(by_artifact)),
        }
    observations = []

    def add(
        artifact: str,
        evaluator: str,
        group: str,
        occasion: str,
        outcome_id: str,
        outcome: float,
        kind: str,
    ) -> None:
        context = by_artifact[artifact]
        record = {key: value for key, value in context.items() if key != "task_id"}
        record.update(
            artifact_id=_alias("artifact", artifact),
            model_id=_alias("model", context["model_id"]),
            evaluator_id=_alias("evaluator", evaluator),
            evaluator_group=group,
            occasion_id=occasion,
            outcome_id=outcome_id,
            outcome=float(outcome),
            assessment_kind=kind,
            observation_id=_alias(
                "observation", canonical_json([artifact, evaluator, occasion, outcome_id, kind])
            ),
        )
        observations.append(record)

    for row, assignment in bound:
        if row["stage"] == "prompt-aware-criteria":
            for criterion in CRITERIA:
                add(
                    assignment["source_artifact_ids"][0],
                    row["rater_hash"],
                    row["panel"],
                    row["assignment_id"],
                    criterion,
                    row["response"][criterion],
                    "human",
                )
    families = {item["judge_id"]: item["family"] for item in panel["judges"]}
    for row in scores:
        add(
            row["artifact_id"],
            row["judge_id"],
            families[row["judge_id"]],
            row["judge_revision"],
            row["role"] + "/" + row["dimension"],
            row["score"],
            "automatic",
        )
    return analyse_calibration_effects(observations, bootstrap_draws=draws, seed=seed)


def analyse_calibration_bundle(
    returns: Iterable[Mapping[str, Any]],
    *,
    bundle_directory: str | Path,
    expected_manifest_hash: str,
    panel: Mapping[str, Any],
    canary_manifest: Mapping[str, Any],
    judge_observations: Iterable[Mapping[str, Any]] = (),
    atomic_outcomes: Iterable[Mapping[str, Any]] = (),
    atomic_tasks: Iterable[Mapping[str, Any]] = (),
    artifact_contexts: Iterable[Mapping[str, Any]] = (),
    bootstrap_samples: int = 2_000,
    crossed_bootstrap_draws: int = 199,
    seed: int = 20261220,
) -> dict[str, Any]:
    """Analyse exact validated returns; this function does not admit human data."""
    samples = _integer(bootstrap_samples, "bootstrap_samples", 100, 20_000)
    seed = _integer(seed, "seed", 0, 2**32 - 1)
    rows = _rows(returns, "returned responses", 60_000)
    scores = _rows(judge_observations, "judge observations")
    outcomes = _rows(atomic_outcomes, "atomic outcomes")
    tasks = _rows(atomic_tasks, "atomic tasks", 1_000)
    contexts = _rows(artifact_contexts, "artifact contexts")
    if (len(rows) + len(scores)) * samples > 20_000_000:
        raise ValueError("analysis exceeds its bounded observation/bootstrap work limit")
    validation = validate_human_calibration_returns(
        rows, bundle_directory=bundle_directory, expected_manifest_hash=expected_manifest_hash
    )
    plan = read_json(Path(bundle_directory) / "restricted/study-plan.json")
    assignments = {item["assignment_id"]: item for item in plan["assignments"]}
    candidates = {
        item["candidate"]["artifact_id"]: item["candidate"] for item in plan["design"]["selections"]
    }
    artifacts = {item["artifact_id"]: item for item in plan["artifact_manifest"]["artifacts"]}
    for row in scores:
        artifact = artifacts.get(row.get("artifact_id"))
        if (
            artifact is None
            or row.get("artifact_id") not in candidates
            or row.get("task_id") != artifact["task_id"]
            or row.get("render_hash") != artifact["sha256"]
        ):
            raise ValueError("judge observation does not match a selected task/render")
        _hash(row.get("question_set_hash"), "question_set_hash")
        if isinstance(row.get("score"), bool) or not isinstance(row.get("score"), (int, float)):
            raise ValueError("judge scores must be numeric JSON probabilities")
    scores.sort(key=canonical_json)
    sensitivity = (
        analyse_judge_sensitivity(
            scores, panel, canary_manifest, bootstrap_samples=samples, seed=seed
        )
        if scores
        else {"status": "unavailable-no-judge-observations"}
    )
    bound = [(row, assignments[row["assignment_id"]]) for row in rows]
    primary: dict[str, list[dict[str, Any]]] = defaultdict(list)
    ratings: dict[tuple[str, str], list[tuple[str, float]]] = defaultdict(list)
    for row, assignment in bound:
        if assignment["repeat_of"]:
            continue
        primary[row["panel"]].append(row)
        if row["stage"] == "prompt-aware-criteria":
            for criterion in CRITERIA:
                ratings[row["panel"], criterion].append(
                    (assignment["source_task_id"], float(row["response"][criterion]))
                )
    human = []
    for name, values in sorted(primary.items()):
        descriptive = analyse_calibration_responses(values)
        human.append(
            {
                "panel": name,
                "primary_records": len(values),
                "valid_by_stage": descriptive["valid_by_stage"],
                "recognition_accuracy": None,
                "recognition_brier_score": None,
                "recognition_status": "unavailable-adjudicated-recognition-labels-required",
                "criterion_ratings": {
                    criterion: _summary(ratings[name, criterion], samples, seed)
                    for criterion in CRITERIA
                    if ratings[name, criterion]
                },
            }
        )
    report = {
        "schema_version": VERSION,
        "evidence_level": "E2",
        "evidence_context": "integrity-verified-offline-analysis",
        "empirical_release_claim_permitted": False,
        "confirmatory_eligible": False,
        "production_eligible": False,
        "bindings": {
            "preparation_manifest": expected_manifest_hash,
            "protocol": plan["authority_bindings"]["protocol"]["sha256"],
            "governance": plan["authority_bindings"]["governance"]["sha256"],
            "study_spec": plan["input_hashes"]["study_spec"],
            "returns": content_hash(rows),
            "judges": content_hash(scores),
            "atomic_outcomes": content_hash(sorted(outcomes, key=canonical_json)),
            "atomic_tasks": content_hash(sorted(tasks, key=canonical_json)),
            "artifact_contexts": content_hash(sorted(contexts, key=canonical_json)),
            "panel": content_hash(panel),
            "canaries": content_hash(canary_manifest),
        },
        "return_validation": {
            key: validation[key]
            for key in ("valid", "complete", "records_received", "by_stage", "raters")
        },
        "missing_assignments": len(validation["missing_assignments"]),
        "repeat_records": sum(bool(assignment["repeat_of"]) for _, assignment in bound),
        "human": human,
        "pairwise": _pairwise(bound, candidates, samples, seed),
        "judge_sensitivity": sensitivity,
        "atomic_calibration": _atomic(
            scores,
            outcomes,
            tasks,
            {key: artifacts[key] for key in candidates},
            candidates,
            samples,
            seed,
        ),
        "crossed_effects": _effects(
            bound, scores, contexts, candidates, panel, crossed_bootstrap_draws, seed
        ),
        "method": {
            "bootstrap_samples": samples,
            "seed": seed,
            "confidence_level": 0.95,
            "uncertainty": "equal-task-percentile-bootstrap-conditional-on-observed-raters",
            "crossed_bootstrap_draws": crossed_bootstrap_draws,
        },
        "limitations": [
            "Integrity does not establish human origin, consent execution or admission.",
            "Reports remain restricted; opaque analytical labels do not establish deidentification.",
            "Repeats are excluded from primary summaries and retained in crossed effects.",
            "No recognition or atomic outcome is inferred from ordinal ratings or defect text.",
            "Task bootstrap intervals do not establish population-rater or temporal generalisation.",
            "Bradley-Terry scores are regularised point estimates; intervals describe pair preference.",
            "Crossed fits are shared advisory candidates with unqualified uncertainty coverage.",
        ],
    }
    # The whole content hash intentionally excludes wall-clock time and its own field.
    report = opaque_source_ids(report)
    report["report_hash"] = content_hash(report)
    return report
