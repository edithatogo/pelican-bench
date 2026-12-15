"""Identity-bound fixture and operational model-canary execution.

The operational path reuses the benchmark runner. Neither path grants empirical
release eligibility or changes the production model registry.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any, Literal, cast

from .adapters import ModelAdapter
from .coercion import parse_bool
from .io import content_hash, file_hash, read_json, read_jsonl, write_json
from .judge_firewall import JudgeFirewallPolicy
from .models import BenchmarkTask, RunManifest, ScoreCard, TrialRecord
from .qualification import ModelQualificationOutcome, evaluate_model_qualification
from .response_retention import ResponseRetentionPolicy, verify_response_retention
from .runner import run_benchmark


def _selected_plan(plan: Mapping[str, Any], model_id: str) -> dict[str, Any]:
    cells = [dict(cell) for cell in plan["cells"] if cell["model_id"] == model_id]
    if not cells:
        raise ValueError(f"model is not present in qualification plan: {model_id}")
    identifiers = [str(cell["cell_id"]) for cell in cells]
    if len(set(identifiers)) != len(identifiers) or any(
        not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", value) for value in identifiers
    ):
        raise ValueError("qualification cell identifiers must be unique safe path components")
    for cell in cells:
        if isinstance(cell["seed"], bool) or not isinstance(cell["seed"], int) or cell["seed"] < 0:
            raise ValueError("qualification cell seed must be a nonnegative integer")
    return {**plan, "models": [model_id], "cells": cells}


def _prepare_identity(root: Path, identity: dict[str, Any]) -> str:
    root.mkdir(parents=True, exist_ok=True)
    path = root / "qualification-identity.json"
    if path.exists():
        if read_json(path) != identity:
            raise ValueError("qualification identity changed; use a separate output directory")
    else:
        if any(root.iterdir()):
            raise ValueError("existing qualification outputs have no bound identity; preserve them")
        write_json(path, identity)
    return content_hash(identity)


def _outcome(value: Mapping[str, Any]) -> ModelQualificationOutcome:
    attempts = value["attempts"]
    if isinstance(attempts, bool) or not isinstance(attempts, int):
        raise ValueError("qualification attempts must be a positive integer")
    return ModelQualificationOutcome(
        cell_id=str(value["cell_id"]),
        retained=parse_bool(value["retained"], field="retained"),
        eventual_success=parse_bool(value["eventual_success"], field="eventual_success"),
        valid_svg=parse_bool(value["valid_svg"], field="valid_svg"),
        secure_render=parse_bool(value["secure_render"], field="secure_render"),
        first_attempt_success=parse_bool(
            value["first_attempt_success"], field="first_attempt_success"
        ),
        attempts=attempts,
        error_type=None if value["error_type"] is None else str(value["error_type"]),
    )


def _read_receipt(path: Path, *, identity_hash: str, cell: Mapping[str, Any]) -> dict[str, Any]:
    raw_value = read_json(path)
    if not isinstance(raw_value, dict):
        raise ValueError("qualification receipt must be an object")
    value = cast("dict[str, Any]", raw_value)
    payload = {key: item for key, item in value.items() if key != "record_hash"}
    if (
        value.get("record_hash") != content_hash(payload)
        or value.get("identity_hash") != identity_hash
        or value.get("cell_hash") != content_hash(cell)
        or value.get("schema_version") != "1.1.0"
    ):
        raise ValueError("qualification receipt identity or content has changed")
    outcome = _outcome(value["outcome"])
    if outcome.cell_id != cell["cell_id"]:
        raise ValueError("qualification receipt references another cell")
    return value


def _write_receipt(
    path: Path,
    *,
    identity_hash: str,
    cell: Mapping[str, Any],
    outcome: ModelQualificationOutcome,
    run_manifest: Mapping[str, Any] | None = None,
) -> None:
    payload = {
        "schema_version": "1.1.0",
        "identity_hash": identity_hash,
        "cell_hash": content_hash(cell),
        "outcome": asdict(outcome),
        "run_manifest": dict(run_manifest) if run_manifest is not None else None,
    }
    write_json(path, {**payload, "record_hash": content_hash(payload)})


def _report_payload(
    plan: Mapping[str, Any],
    identity: Mapping[str, Any],
    outcomes: list[ModelQualificationOutcome],
    *,
    executed: int,
    resumed: int,
) -> dict[str, Any]:
    return {
        "schema_version": "1.1.0",
        "model_id": identity["model_id"],
        "identity_hash": content_hash(identity),
        "evidence_context": identity["evidence_context"],
        "evidence_level": "E2",
        "empirical_release_claim_permitted": False,
        "production_eligible": False,
        "executed_cells": executed,
        "resumed_cells": resumed,
        "results": [item.as_dict() for item in evaluate_model_qualification(plan, outcomes)],
        "outcome_hash": content_hash([asdict(item) for item in outcomes]),
    }


def _report(
    root: Path,
    plan: Mapping[str, Any],
    identity: Mapping[str, Any],
    outcomes: list[ModelQualificationOutcome],
    *,
    executed: int,
    resumed: int,
) -> dict[str, Any]:
    payload = _report_payload(plan, identity, outcomes, executed=executed, resumed=resumed)
    write_json(root / "qualification-report.json", payload)
    return payload


def run_fixture_model_qualification(
    plan: dict[str, Any], *, model_id: str, output: str | Path
) -> dict[str, Any]:
    """Exercise persistence and gate arithmetic with explicitly synthetic outcomes."""
    selected = _selected_plan(plan, model_id)
    root = Path(output)
    identity = {
        "schema_version": "1.1.0",
        "evidence_context": "synthetic-fixture",
        "plan_hash": content_hash(plan),
        "model_id": model_id,
        "adapter_id": "pelicanbench/qualification-fixture",
        "model_revision": "fixture-v1",
    }
    identity_hash = _prepare_identity(root, identity)
    outcomes: list[ModelQualificationOutcome] = []
    executed = 0
    resumed = 0
    for cell in selected["cells"]:
        path = root / "cells" / f"{cell['cell_id']}.json"
        if path.exists():
            receipt = _read_receipt(path, identity_hash=identity_hash, cell=cell)
            outcome = _outcome(receipt["outcome"])
            resumed += 1
        else:
            outcome = ModelQualificationOutcome(
                cell_id=str(cell["cell_id"]),
                retained=True,
                eventual_success=True,
                valid_svg=True,
                secure_render=True,
                first_attempt_success=True,
            )
            _write_receipt(path, identity_hash=identity_hash, cell=cell, outcome=outcome)
            executed += 1
        outcomes.append(outcome)
    return _report(root, selected, identity, outcomes, executed=executed, resumed=resumed)


def _verified_file(root: Path, record: Mapping[str, Any]) -> Path:
    path = (root / str(record["path"])).resolve()
    if (
        not path.is_relative_to(root.resolve())
        or not path.is_file()
        or path.stat().st_size != record["bytes"]
        or file_hash(path) != record["sha256"]
    ):
        raise ValueError("qualification run artifact is missing, changed or outside its root")
    return path


def _retained_outcome(
    run_path: Path,
    *,
    cell: Mapping[str, Any],
    identity: Mapping[str, Any],
) -> ModelQualificationOutcome:
    """Derive qualification from a verified retained run, not a receipt's flags."""
    manifest = RunManifest.model_validate(read_json(run_path / "run-manifest.json"))
    retention_value = identity.get("response_retention")
    response_retention = None
    if retention_value is not None:
        response_retention = ResponseRetentionPolicy(max_bytes=retention_value["max_bytes"])
        if response_retention.as_dict() != retention_value:
            raise ValueError("qualification response retention policy is malformed")
    if manifest.configuration.get("response_retention") != retention_value:
        raise ValueError("qualification response retention policy differs from its identity")
    for name in (
        "model_id",
        "model_revision",
        "adapter_id",
        "benchmark_commit",
        "environment_digest",
    ):
        if getattr(manifest, name) != identity[name]:
            raise ValueError("qualification run identity does not match its execution")
    for artifact in manifest.artifacts:
        if (
            response_retention is not None
            and artifact.path.startswith("responses/")
            and artifact.bytes > response_retention.max_bytes
        ):
            raise ValueError("qualification response artifact exceeds its retention bound")
        _verified_file(run_path, artifact.model_dump())
    required = {"results.jsonl", "trials.jsonl", "failures.jsonl", "scorer-manifest.json"}
    if not required.issubset({artifact.path for artifact in manifest.artifacts}):
        raise ValueError("qualification run is missing required retained artifacts")
    records = read_jsonl(run_path / "results.jsonl")
    if len(records) != 1:
        raise ValueError("qualification cell must retain exactly one trial")
    trial = TrialRecord.model_validate(records[0]["trial"])
    if (
        trial.task_id != cell["task_id"]
        or trial.seed != cell["seed"]
        or manifest.trial_ids != (trial.trial_id,)
    ):
        raise ValueError("qualification trial does not match its cell")
    if response_retention is not None:
        verify_response_retention(run_path, trial, response_retention, manifest.artifacts)
    score_value = records[0]["scorecard"]
    score = None if score_value is None else ScoreCard.model_validate(score_value)
    success = trial.status == "success"
    valid_svg = bool(score and score.critical_gates.get("safe_and_parseable"))
    secure_render = bool(
        valid_svg
        and score
        and score.critical_gates.get("nonblank_render")
        and score.critical_gates.get("judge_input_safe")
    )
    error_type = trial.error_type
    if success and not secure_render:
        error_type = "JudgeInputQuarantined" if valid_svg else "UnsafeSVG"
    return ModelQualificationOutcome(
        cell_id=str(cell["cell_id"]),
        retained=True,
        eventual_success=success,
        valid_svg=valid_svg,
        secure_render=secure_render,
        first_attempt_success=success and trial.attempts == 1,
        attempts=trial.attempts,
        error_type=error_type,
    )


def _qualification_inputs(
    plan: Mapping[str, Any],
    tasks: Iterable[BenchmarkTask],
    *,
    model_id: str,
    model_revision: str,
    adapter_id: str,
    benchmark_commit: str,
    environment_digest: str,
    adapter_configuration_hash: str,
    judge_policy: JudgeFirewallPolicy | None,
    evidence_context: Literal["operational-canary", "synthetic-fixture"],
    response_retention: ResponseRetentionPolicy | None = None,
) -> tuple[dict[str, Any], dict[str, BenchmarkTask], dict[str, Any]]:
    if evidence_context not in {"operational-canary", "synthetic-fixture"}:
        raise ValueError("unsupported qualification evidence context")
    if response_retention is not None and type(response_retention) is not ResponseRetentionPolicy:
        raise ValueError("qualification requires a validated response retention policy")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", adapter_configuration_hash):
        raise ValueError("adapter_configuration_hash must be a prefixed SHA-256 digest")
    for field, value in (
        ("model_revision", model_revision),
        ("benchmark_commit", benchmark_commit),
        ("environment_digest", environment_digest),
    ):
        if not value.strip() or value.casefold() in {"unknown", "latest", "main", "working-tree"}:
            raise ValueError(f"qualification requires an explicit immutable {field}")
    selected = _selected_plan(plan, model_id)
    task_values = tuple(tasks)
    task_map = {task.task_id: task for task in task_values}
    if len(task_map) != len(task_values):
        raise ValueError("qualification tasks must have unique identifiers")
    needed = {str(cell["task_id"]) for cell in selected["cells"]}
    if not needed.issubset(task_map):
        raise ValueError("qualification plan references a missing task")
    if any(task_map[key].benchmark_release != plan["benchmark_release"] for key in needed):
        raise ValueError("qualification task release does not match the plan")
    identity = {
        "schema_version": "1.1.0",
        "evidence_context": evidence_context,
        "plan_hash": content_hash(plan),
        "task_set_hash": content_hash(
            [task_map[key].model_dump(mode="json") for key in sorted(needed)]
        ),
        "model_id": model_id,
        "model_revision": model_revision,
        "adapter_id": adapter_id,
        "adapter_configuration_hash": adapter_configuration_hash,
        "benchmark_commit": benchmark_commit,
        "environment_digest": environment_digest,
        "judge_policy_hash": (judge_policy or JudgeFirewallPolicy()).policy_hash,
        **({"response_retention": response_retention.as_dict()} if response_retention else {}),
    }
    return selected, task_map, identity


def _verified_retained_cell(
    root: Path,
    *,
    cell: Mapping[str, Any],
    identity: Mapping[str, Any],
    identity_hash: str,
) -> ModelQualificationOutcome:
    receipt = _read_receipt(
        root / "cells" / f"{cell['cell_id']}.json", identity_hash=identity_hash, cell=cell
    )
    expected_manifest = f"runs/{cell['cell_id']}/run-manifest.json"
    if receipt["run_manifest"]["path"] != expected_manifest:
        raise ValueError("qualification receipt references another run manifest")
    _verified_file(root, receipt["run_manifest"])
    outcome = _retained_outcome(root / "runs" / str(cell["cell_id"]), cell=cell, identity=identity)
    if asdict(outcome) != receipt["outcome"]:
        raise ValueError("qualification outcome does not match retained run evidence")
    return outcome


def run_model_qualification(
    plan: Mapping[str, Any],
    tasks: Iterable[BenchmarkTask],
    adapter: ModelAdapter,
    *,
    output: str | Path,
    benchmark_commit: str,
    environment_digest: str,
    adapter_configuration_hash: str,
    judge_policy: JudgeFirewallPolicy | None = None,
    evidence_context: Literal["operational-canary", "synthetic-fixture"] = "operational-canary",
    response_retention: ResponseRetentionPolicy | None = None,
) -> dict[str, Any]:
    """Execute real adapter canaries after the caller explicitly authorizes execution.

    This is a single-writer, bounded qualification run, not a campaign coordinator.
    Completed receipts resume only against identical inputs and intact artifacts.
    A partial run without a receipt is preserved and requires explicit recovery.
    """
    if response_retention is not None and adapter.response_retention != response_retention:
        raise ValueError("qualification response retention must match the adapter policy")
    selected, task_map, identity = _qualification_inputs(
        plan,
        tasks,
        model_id=adapter.model_id,
        model_revision=adapter.model_revision,
        adapter_id=adapter.adapter_id,
        benchmark_commit=benchmark_commit,
        environment_digest=environment_digest,
        adapter_configuration_hash=adapter_configuration_hash,
        judge_policy=judge_policy,
        evidence_context=evidence_context,
        response_retention=response_retention,
    )
    root = Path(output)
    identity_hash = _prepare_identity(root, identity)
    outcomes: list[ModelQualificationOutcome] = []
    executed = 0
    resumed = 0
    for cell in selected["cells"]:
        receipt_path = root / "cells" / f"{cell['cell_id']}.json"
        run_path = root / "runs" / str(cell["cell_id"])
        if receipt_path.exists():
            outcome = _verified_retained_cell(
                root, cell=cell, identity=identity, identity_hash=identity_hash
            )
            resumed += 1
        else:
            if run_path.exists():
                raise ValueError(
                    "partial qualification run has no completed receipt; preserve and recover it"
                )
            run_path.mkdir(parents=True, exist_ok=False)
            run_benchmark(
                [task_map[str(cell["task_id"])]],
                adapter,
                output_directory=run_path,
                seed=int(cell["seed"]),
                benchmark_commit=benchmark_commit,
                environment_digest=environment_digest,
                judge_policy=judge_policy,
                continue_on_error=True,
                response_retention=response_retention,
            )
            outcome = _retained_outcome(run_path, cell=cell, identity=identity)
            manifest_path = run_path / "run-manifest.json"
            _write_receipt(
                receipt_path,
                identity_hash=identity_hash,
                cell=cell,
                outcome=outcome,
                run_manifest={
                    "path": manifest_path.relative_to(root).as_posix(),
                    "sha256": file_hash(manifest_path),
                    "bytes": manifest_path.stat().st_size,
                },
            )
            executed += 1
        outcomes.append(outcome)
    return _report(root, selected, identity, outcomes, executed=executed, resumed=resumed)


def verify_retained_model_qualification(
    plan: Mapping[str, Any],
    tasks: Iterable[BenchmarkTask],
    *,
    output: str | Path,
    model_id: str,
    model_revision: str,
    adapter_id: str,
    benchmark_commit: str,
    environment_digest: str,
    adapter_configuration_hash: str,
    judge_policy: JudgeFirewallPolicy | None = None,
    expected_executed_cells: int | None = None,
    expected_resumed_cells: int | None = None,
    response_retention: ResponseRetentionPolicy | None = None,
) -> dict[str, Any]:
    """Verify nine retained operational cells without execution or filesystem writes.

    The caller supplies the expected source, runtime and adapter identities. Report
    flags alone cannot satisfy verification. Fresh callers should require nine
    executed cells and zero resumes; retained bytes cannot establish when a prior
    cell was resumed. Valid failure evidence may still report an unqualified model.
    """
    selected, _, identity = _qualification_inputs(
        plan,
        tasks,
        model_id=model_id,
        model_revision=model_revision,
        adapter_id=adapter_id,
        benchmark_commit=benchmark_commit,
        environment_digest=environment_digest,
        adapter_configuration_hash=adapter_configuration_hash,
        judge_policy=judge_policy,
        evidence_context="operational-canary",
        response_retention=response_retention,
    )
    if len(selected["cells"]) != 9:
        raise ValueError("retained qualification must contain exactly nine cells")
    root = Path(output)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("retained qualification must be a real directory")
    try:
        record_paths = [root / "qualification-identity.json", root / "qualification-report.json"]
        for cell in selected["cells"]:
            record_paths.extend(
                (
                    root / "cells" / f"{cell['cell_id']}.json",
                    root / "runs" / str(cell["cell_id"]) / "run-manifest.json",
                )
            )
        for path in record_paths:
            if (
                not path.resolve().is_relative_to(root.resolve())
                or path.is_symlink()
                or not path.is_file()
                or not 0 < path.stat().st_size <= 2 * 1024 * 1024
            ):
                raise ValueError("retained qualification records must be bounded internal files")
        if read_json(root / "qualification-identity.json") != identity:
            raise ValueError("retained qualification identity differs from expected inputs")
        raw_report = read_json(root / "qualification-report.json")
        if not isinstance(raw_report, dict):
            raise ValueError("retained qualification report must be an object")
        report = cast("dict[str, Any]", raw_report)
        executed, resumed = report.get("executed_cells"), report.get("resumed_cells")
        if (
            type(executed) is not int
            or type(resumed) is not int
            or executed < 0
            or resumed < 0
            or executed + resumed != 9
            or (expected_executed_cells is not None and executed != expected_executed_cells)
            or (expected_resumed_cells is not None and resumed != expected_resumed_cells)
        ):
            raise ValueError("retained qualification execution totals do not match")
        outcomes = [
            _verified_retained_cell(
                root, cell=cell, identity=identity, identity_hash=content_hash(identity)
            )
            for cell in selected["cells"]
        ]
        expected = _report_payload(selected, identity, outcomes, executed=executed, resumed=resumed)
        if content_hash(report) != content_hash(expected):
            raise ValueError("retained qualification report differs from verified outcomes")
        return report
    except (KeyError, TypeError, IndexError, AttributeError, RecursionError) as exc:
        raise ValueError("retained qualification evidence is malformed") from exc


__all__ = [
    "run_fixture_model_qualification",
    "run_model_qualification",
    "verify_retained_model_qualification",
]
