#!/usr/bin/env python3
"""Replay the T16 scripted study packet without model calls or learning promotion."""

from __future__ import annotations

import argparse
import hashlib
import platform
import sys
from dataclasses import asdict
from pathlib import Path
from statistics import mean
from typing import Annotated, Any, Literal

from pydantic import Field

from pelicanbench.autonomous import (
    ScriptedPolicy,
    reference_pelican_bicycle_actions,
    run_autonomous_agent,
)
from pelicanbench.io import content_hash, file_hash, read_json, write_json
from pelicanbench.models import StrictModel, TrajectoryEvent, TrialRecord
from pelicanbench.self_learning import LearningRecord, can_auto_promote
from pelicanbench.simulation import FaultInjection, assert_deterministic_replay
from pelicanbench.trajectory import evaluate_trajectory

TRACK = Path("conductor/tracks/t16-trajectories-self-learning-and-skill-acquisition")
ActionIndex = Annotated[int, Field(ge=0, le=8, strict=True)]
SOURCE_PATHS = (
    "scripts/replay_t16_transfer.py",
    "src/pelicanbench/autonomous.py",
    "src/pelicanbench/canvas.py",
    "src/pelicanbench/environments.py",
    "src/pelicanbench/io.py",
    "src/pelicanbench/models.py",
    "src/pelicanbench/self_learning.py",
    "src/pelicanbench/simulation.py",
    "src/pelicanbench/trajectory.py",
    "pyproject.toml",
    "uv.lock",
)
METRICS = (
    "goal_success",
    "final_score",
    "improvement",
    "repeated_state_fraction",
    "state_preserving_actions",
    "error_rate",
    "error_clearance_count",
    "verified_goal_recovery",
    "brier_score",
)


class FaultSpec(StrictModel):
    index: int = Field(ge=0, le=63, strict=True)
    replacement: dict[str, Any]


class Arm(StrictModel):
    condition_id: Literal["baseline", "transfer"]
    action_indices: tuple[ActionIndex, ...] = Field(min_length=1, max_length=64)
    faults: tuple[FaultSpec, ...] = Field(max_length=64)
    probability_success: float = Field(ge=0, le=1, strict=True)


class Scenario(StrictModel):
    scenario_id: str = Field(min_length=1)
    target_indices: tuple[ActionIndex, ...] = Field(min_length=1, max_length=8)


class Comparison(Scenario):
    comparison_id: str = Field(min_length=1)
    role: Literal["primary", "attribution-control"]
    max_steps: int = Field(ge=1, le=64, strict=True)
    seed: int = Field(ge=0, strict=True)
    arms: tuple[Arm, ...] = Field(min_length=1, max_length=2)


class Packet(StrictModel):
    schema_version: Literal["pelicanbench.t16-replay.v1"]
    evidence_kind: Literal["synthetic-fixture"]
    source_main: str = Field(pattern=r"^[0-9a-f]{40}$")
    learning_ledger_reference: str
    reference_source_blob: str = Field(pattern=r"^[0-9a-f]{40}$")
    acquisition: tuple[Scenario, ...] = Field(min_length=1, max_length=8)
    comparisons: tuple[Comparison, ...] = Field(min_length=1, max_length=64)


def replay(root: Path, value: dict[str, Any]) -> dict[str, Any]:
    """Qualify fixed public scripts; no empirical or normative authority is accepted."""
    packet = Packet.model_validate(value)
    root = root.resolve()
    if Path(__file__).resolve() != root / "scripts/replay_t16_transfer.py":
        raise ValueError("replay script does not belong to the declared source root")
    for name in SOURCE_PATHS:
        if name.startswith("src/"):
            module = sys.modules[name.removeprefix("src/").removesuffix(".py").replace("/", ".")]
            if Path(module.__file__).resolve() != root / name:
                raise ValueError("imported implementation does not match the declared source root")
    source = (root / "src/pelicanbench/autonomous.py").read_bytes()
    source_blob = hashlib.sha1(
        f"blob {len(source)}\0".encode() + source, usedforsecurity=False
    ).hexdigest()
    if source_blob != packet.reference_source_blob:
        raise ValueError("frozen reference actions source changed")
    reference = reference_pelican_bicycle_actions()
    identities = [item.comparison_id for item in packet.comparisons]
    if len(set(identities)) != len(identities):
        raise ValueError("comparison identifiers must be unique")
    primary = [item.scenario_id for item in packet.comparisons if item.role == "primary"]
    if not primary or len(set(primary)) != len(primary):
        raise ValueError("primary comparisons require distinct scenarios")

    def goal(scenario: Scenario) -> str:
        receipt = assert_deterministic_replay(reference[i] for i in scenario.target_indices)
        if receipt.error_count or receipt.final_state_hash == content_hash({}):
            raise ValueError("scenario target must be a nonempty valid reference state")
        return receipt.final_state_hash

    acquisition_ids = {item.scenario_id for item in packet.acquisition}
    acquisition_hashes = {goal(item) for item in packet.acquisition}
    acquisition_actions = {i for item in packet.acquisition for i in item.target_indices}
    scenario_inputs: dict[str, str] = {}
    for case in packet.comparisons:
        target = goal(case)
        if (
            case.scenario_id in acquisition_ids
            or target in acquisition_hashes
            or acquisition_actions.intersection(case.target_indices)
        ):
            raise ValueError("held-out inputs overlap acquisition scenarios or content")
        if case.scenario_id in scenario_inputs and scenario_inputs[case.scenario_id] != target:
            raise ValueError("inconsistent scenario input")
        if target in scenario_inputs.values() and scenario_inputs.get(case.scenario_id) != target:
            raise ValueError("duplicate held-out content under different scenario identifiers")
        scenario_inputs[case.scenario_id] = target
        if len(case.arms) != 2 or {arm.condition_id for arm in case.arms} != {
            "baseline",
            "transfer",
        }:
            raise ValueError("each comparison requires baseline and transfer exactly once")
        if case.arms[0].faults != case.arms[1].faults:
            raise ValueError("paired arms require matched faults")
        allowed = set(case.target_indices) | {
            i for i, action in enumerate(reference) if action["type"] == "checkpoint"
        }
        for arm in case.arms:
            if not set(arm.action_indices) <= allowed:
                raise ValueError("attempt includes actions outside its declared held-out input")
        for fault in case.arms[0].faults:
            if any(
                fault.index >= min(len(arm.action_indices), case.max_steps) for arm in case.arms
            ):
                raise ValueError("fault must occur within the actual attempt budget")
            if case.arms[0].action_indices[fault.index] != case.arms[1].action_indices[fault.index]:
                raise ValueError("matched faults must replace the same requested action")

    source_hashes = {name: file_hash(root / name) for name in SOURCE_PATHS}
    runtime = {"python": platform.python_version(), "source_hashes": source_hashes}
    packet_hash = content_hash(packet.model_dump(mode="json"))
    rows: list[dict[str, Any]] = []
    for case in packet.comparisons:
        arms: dict[str, Any] = {}
        target = scenario_inputs[case.scenario_id]
        for arm in case.arms:
            receipt = assert_deterministic_replay(
                [reference[i] for i in arm.action_indices[: case.max_steps]],
                seed=case.seed,
                faults=[FaultInjection(item.index, item.replacement) for item in arm.faults],
            )
            run = run_autonomous_agent(
                ScriptedPolicy([step.executed_action for step in receipt.steps]),
                max_steps=case.max_steps,
            )
            if (
                run.final_state_hash != receipt.final_state_hash
                or content_hash(run.final_svg.encode()) != receipt.final_svg_hash
                or [(event.state_hash, event.error) for event in run.events]
                != [(step.observation_hash, step.error) for step in receipt.steps]
            ):
                raise ValueError("autonomous and simulation replay disagree")
            events = [
                TrajectoryEvent(
                    index=0,
                    timestamp="fixture:initial",
                    action={"type": "initial-observation"},
                    state_hash=content_hash({}),
                    score=0.0,
                )
            ]
            events.extend(
                TrajectoryEvent(
                    index=event.step + 1,
                    timestamp=f"fixture:step:{event.step}",
                    action=event.action,
                    state_hash=event.state_hash,
                    score=None if event.error is not None else float(event.state_hash == target),
                    error=event.error,
                )
                for event in run.events
            )
            metrics = asdict(evaluate_trajectory(events))
            terminal_error = run.events[-1].error
            invocation_ok = run.terminated and terminal_error is None
            goal_matches = run.final_state_hash == target
            success = invocation_ok and goal_matches
            failed_faults = [
                fault.index
                for fault in arm.faults
                if receipt.steps[fault.index].error is not None
                and receipt.steps[fault.index].requested_action
                != receipt.steps[fault.index].executed_action
            ]
            recovered = (
                success
                and bool(failed_faults)
                and all(
                    receipt.steps[index].requested_action
                    in [reference[i] for i in case.target_indices]
                    and any(
                        event.step > index
                        and event.action == receipt.steps[index].requested_action
                        and events[event.step].state_hash != event.state_hash
                        and event.error is None
                        for event in run.events
                    )
                    for index in failed_faults
                )
            )
            trial = TrialRecord(
                trial_id=(
                    "fixture:t16:"
                    + content_hash([packet_hash, case.comparison_id, arm.condition_id])[7:]
                ),
                task_id=f"fixture:{case.scenario_id}:{arm.condition_id}",
                scenario_id=case.scenario_id,
                prompt_id="fixture:" + target[7:],
                condition_id=arm.condition_id,
                model_id="fixture:scripted-policy",
                model_revision=packet.reference_source_blob,
                adapter_id="pelican-canvas-scripted-fixture",
                seed=case.seed,
                status="success" if invocation_ok else "generation-failed",
                artifact_id=receipt.final_svg_hash,
                raw_response_hash=content_hash(asdict(run)),
                error_type=None
                if invocation_ok
                else ("step-budget-exhausted" if not run.terminated else "terminal-action-error"),
                error_message=None if invocation_ok else terminal_error or "step budget exhausted",
                metadata={"evidence_kind": "synthetic-fixture", "goal_success": success},
            )
            arms[arm.condition_id] = {
                "trial": trial.model_dump(mode="json"),
                "simulation": receipt.as_dict(),
                "autonomous": asdict(run),
                "trajectory": [event.model_dump(mode="json") for event in events],
                "trajectory_metrics": metrics,
                "goal_success": success,
                "goal_state_matches": goal_matches,
                "final_score": metrics["final_score"],
                "improvement": metrics["improvement"],
                "repeated_state_fraction": metrics["repeated_state_fraction"],
                "state_preserving_actions": sum(
                    event.error is None and events[event.step].state_hash == event.state_hash
                    for event in run.events
                ),
                "error_rate": metrics["error_rate"],
                "error_clearance_count": run.recovery_count,
                "verified_goal_recovery": recovered,
                "termination_reason": run.termination_reason,
                "planned_actions": len(arm.action_indices),
                "executed_actions": len(run.events),
                "probability_success": arm.probability_success,
                "brier_score": (arm.probability_success - float(success)) ** 2,
            }
        rows.append(
            {
                "comparison_id": case.comparison_id,
                "role": case.role,
                "pair_key": {
                    "scenario_id": case.scenario_id,
                    "target_state_hash": target,
                    "model_id": "fixture:scripted-policy",
                    "model_revision": packet.reference_source_blob,
                    "runtime_hash": content_hash(runtime),
                    "seed": case.seed,
                    "max_steps": case.max_steps,
                },
                "arms": arms,
                "delta": {
                    name: arms["transfer"][name] - arms["baseline"][name] for name in METRICS
                },
            }
        )
    proposal = LearningRecord(
        track="T16",
        phase="P2",
        observation="Public scripted fixture replay; no observed model learning",
        evidence=(packet.learning_ledger_reference,),
        strategy="Predeclared retry under a matched action budget",
        result="Fixture qualification only",
        proposed_heuristic="Retry a failed action once within the admitted budget",
        confidence=0.5,
        scope="synthetic fixtures only",
        review_trigger="Approved held-out empirical study and accountable human decision",
    )
    report = {
        "schema_version": "pelicanbench.t16-replay-report.v1",
        "packet_hash": packet_hash,
        "runtime": runtime,
        "evidence_level": "E2",
        "evidence_kind": "synthetic-fixture",
        "empirical_transfer_demonstrated": False,
        "auto_promotion_allowed": can_auto_promote(proposal),
        "learning_ledger_reference": packet.learning_ledger_reference,
        "attempt_count": 2 * len(rows),
        "primary_scenarios": len(primary),
        "comparisons": rows,
        "primary_mean_delta": {
            name: mean(row["delta"][name] for row in rows if row["role"] == "primary")
            for name in METRICS
        },
        "mean_brier_all_attempts": mean(
            arm["brier_score"] for row in rows for arm in row["arms"].values()
        ),
        "uncertainty": "Not estimated: deterministic scripted fixtures are not an empirical sample",
    }
    return {**report, "report_hash": content_hash(report)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--packet", type=Path, default=TRACK / "study/fixture-packet.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output exists; retain the previous attempt and choose a fresh path")
    packet_path = args.root / args.packet
    if packet_path.stat().st_size > 1_048_576:
        parser.error("packet exceeds the 1 MiB replay limit")
    report = replay(args.root, read_json(packet_path))
    write_json(args.output, report)
    print(report["report_hash"])


if __name__ == "__main__":
    main()
