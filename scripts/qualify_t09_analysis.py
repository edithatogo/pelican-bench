#!/usr/bin/env python3
"""Reproduce T09 design and index limitations without fitting empirical outcomes."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import platform
import sys
from collections import Counter
from dataclasses import asdict
from math import sqrt
from pathlib import Path
from statistics import NormalDist

from pelicanbench.crossed_candidate import CrossedObservation, CrossedSpecification
from pelicanbench.crossed_scalable import prepare_design
from pelicanbench.io import content_hash, file_hash, read_json, read_jsonl
from pelicanbench.pilot import load_tasks
from pelicanbench.power_simulation import simulate_design_power
from pelicanbench.prospective import build_prospective_pilot_plan
from pelicanbench.protocol import verify_study_protocol
from pelicanbench.statistics import Observation, estimate_interaction

# Amendment 011 archived r10. Only the received r11 lock describes the current files.
INPUTS = {
    "benchmark/protocol/v1-study-lock.json": "26b39d9699e92c5cd7e96ab148971a68d955a6cd8c907f7c10c47a727e687d2a",
    "benchmark/protocol/archive/v1-study-lock-r10.json": "31f3f49091aa88dedc3776f035cd9fbfac5e47fdd33a6434cbc422094ac92d59",
    "benchmark/tasks/v1-candidate.jsonl": "ff1702201c02d92171b88ab9d6c70ae28e9a517a9fe5e0422bc28797691e40a2",
    "benchmark/design/power-simulation.json": "4ce32b67cd66cbae37105e2fe8c7ff1da3f2cab1f37c13fbadab673d5dc49c4f",
    "benchmark/qualification/t09-crossed-reml-plan.json": "ec13bdcad2f7d5f52abebd16415683d2874fd3dc6f6e06e5f9599735a32e5810",
    "benchmark/qualification/t09-crossed-scalable-plan.json": "887b0f6fc6685ef050282bc4fa4f793acc065d4b7ca292b83528f3417cae5533",
}
PANEL = "pelicanbench-interface-confirmatory-v1"


def source_identity(root: Path) -> dict[str, str]:
    sources = {}
    for name in (
        "crossed_candidate",
        "crossed_scalable",
        "io",
        "models",
        "pilot",
        "power_simulation",
        "prospective",
        "protocol",
        "statistics",
    ):
        relative = f"src/pelicanbench/{name}.py"
        actual = getattr(sys.modules.get(f"pelicanbench.{name}"), "__file__", None)
        if not actual or Path(actual).resolve() != (root / relative).resolve():
            raise ValueError(f"imported source is outside the requested checkout: {name}")
        sources[relative] = file_hash(Path(actual))
    return sources


def bind_inputs(root: Path) -> dict:
    for path, digest in INPUTS.items():
        if file_hash(root / path) != f"sha256:{digest}":
            raise ValueError(f"T09 qualification input changed: {path}")
    lock = read_json(root / "benchmark/protocol/v1-study-lock.json")
    verification = verify_study_protocol(root, lock)
    if not verification.valid:
        raise ValueError(f"r11 protocol verification failed: {verification.as_dict()}")
    return {
        "protocol": verification.as_dict(),
        "protocol_revision": lock["protocol_revision"],
        "task_identity_commitment": lock["task_identity_commitment"],
        "inputs": {path: file_hash(root / path) for path in INPUTS},
        "locked_inputs": {row["path"]: row["sha256"] for row in lock["files"]},
    }


def allocation_diagnostics(root: Path) -> dict:
    tasks = load_tasks(root / "benchmark/tasks/v1-candidate.jsonl")
    task_map = {task.task_id: task for task in tasks}
    task_design = read_json(root / "benchmark/tasks/v1-candidate-design.json")
    commitment = read_json(root / "benchmark/tasks/v1-candidate-commitment.json")
    plan = build_prospective_pilot_plan(
        tasks,
        read_json(root / "benchmark/models/prospective-panel.json"),
        task_identity_commitment=commitment["commitment"],
        replicates=task_design["replicates"]["primary_confirmatory"],
        base_seed=task_design["seed"],
    )
    cells = [cell.as_dict() for cell in plan.cells]
    retained = read_jsonl(root / "benchmark/evidence/snapshots/prospective-pilot-plan-cells.jsonl")
    if cells != retained:
        raise ValueError("prospective allocation differs from the received deterministic snapshot")
    primary = [cell for cell in plan.cells if cell.task_panel_id == PANEL]
    judges = read_json(root / "benchmark/judges/prospective-panel.json")["judges"]
    roles = {}
    for role in ("blind-open-set", "prompt-aware-atomic"):
        panel = [judge for judge in judges if role in judge["roles"]]
        rows = []
        for cell in primary:
            task = task_map[cell.task_id]
            for judge in panel:
                rows.append(
                    CrossedObservation(
                        observation_id=f"{cell.cell_id}/{judge['judge_id']}",
                        artifact_id=cell.cell_id,
                        model_id=cell.model_id,
                        animal=task.animal.id,
                        mobile_object=task.mobile_object.id,
                        interface_class=task.metadata["interface_stratum"],
                        prompt_formulation=task.metadata["prompt_variant"],
                        scenario_id=cell.scenario_id,
                        replicate=cell.replicate,
                        evaluator_id=judge["judge_id"],
                        evaluator_group=judge["family"],
                        occasion_id="allocation-only",
                        outcome=0.0,
                        outcome_id="design-only-placeholder",
                        task_panel=PANEL,
                        condition_id="design-only-direct",
                        wave_id="design-only-initial",
                        assessment_kind="automatic",
                    )
                )
        specification = CrossedSpecification(
            outcome_id="design-only-placeholder",
            assessment_kind="automatic",
            target_interaction=("pelican", "bicycle"),
        )
        try:
            design = prepare_design(rows, specification)
            result = {"estimable": True, "fixed_columns": len(design.column_names)}
        except ValueError as error:
            # Only the anticipated structural rejection is an established result.
            if str(error) != "a covariance component is absorbed by the fixed-effect design":
                raise
            result = {"estimable": False, "reason": str(error)}
        roles[role] = {
            **result,
            "evaluators": panel,
            "ratings": len(rows),
            "evaluators_per_family": dict(Counter(judge["family"] for judge in panel)),
            "design_input_hash": content_hash([row.model_dump(mode="json") for row in rows]),
            "specification": specification.model_dump(mode="json"),
            "outcomes_measured_or_fitted": False,
        }
    primary_tasks = [task for task in tasks if task.metadata["panel_id"] == PANEL]
    return {
        "scope": "allocation-only; zero placeholders are never observations or fitted outcomes",
        "allocation_hash": content_hash(cells),
        "all_planned_generations": len(cells),
        "primary_artifacts": len(primary),
        "primary_tasks": len(primary_tasks),
        "primary_semantic_scenarios": len({cell.scenario_id for cell in primary}),
        "models": len({cell.model_id for cell in primary}),
        "animals": len({task.animal.id for task in primary_tasks}),
        "objects": len({task.mobile_object.id for task in primary_tasks}),
        "interfaces": len({task.metadata["interface_stratum"] for task in primary_tasks}),
        "replicates": sorted({cell.replicate for cell in primary}),
        "roles": roles,
        "prospective_allocation_qualified": False,
        "limitation": "The prior 1152-artifact scale uses 6 objects, 3 interfaces, 4 replicates "
        "and 2 evaluators per family; matching row count is not matching allocation.",
    }


def index_controls() -> dict:
    cases = {}
    for name in ("balanced-additive", "nested-relation", "singleton"):
        rows = []
        objects = (
            ("bicycle", "unicycle", "kayak", "canoe")
            if name == "nested-relation"
            else ("bicycle", "unicycle")
        )
        for animal in ("pelican", "heron"):
            for obj in objects:
                for replicate in range(1, 2 if name == "singleton" else 4):
                    relation = "paddles" if obj in ("kayak", "canoe") else "rides_on"
                    if name == "nested-relation":
                        score = 0.8 if relation == "rides_on" else 0.4
                    else:
                        score = 0.4 + 0.1 * (animal == "pelican") + 0.1 * (obj == "bicycle")
                        if name == "singleton" and animal == "pelican" and obj == "bicycle":
                            score += 0.2
                    rows.append(
                        Observation(
                            "synthetic-control",
                            animal,
                            obj,
                            score,
                            relation=relation,
                            scenario_id=f"{animal}-{obj}",
                            replicate=replicate,
                        )
                    )
        fitted = estimate_interaction(rows, bootstrap_samples=100, seed=1)[0]
        cases[name] = {
            "input_hash": content_hash([asdict(row) for row in rows]),
            "observations": len(rows),
            "result": asdict(fitted),
            "generating_animal_object_interaction": 0.2 if name == "singleton" else 0.0,
        }
    return {
        "scope": "deterministic software controls; not measured human or model outcomes",
        "cases": cases,
        "adjusted_interaction_qualified": False,
        "limitation": "The frozen marginal residual double-counts nested object/relation "
        "margins and can have degenerate uncertainty; it is not the crossed "
        "candidate target-interaction coefficient.",
    }


def power_controls(root: Path) -> dict:
    # Same independent large-sample case and tolerance as the received power tests.
    spec = {
        "replicate_options": [3],
        "seed": 712,
        "target_power": 0.8,
        "tasks_per_model": 128,
        "baseline_probability": 0.4,
        "effect_size": 0.1,
        "intraclass_correlation": 0.0,
        "failure_probability": 0.0,
        "simulations": 8000,
    }
    report = simulate_design_power(spec)
    row = report["scenarios"][0]
    normal = NormalDist()
    standard_error = sqrt((0.4 * 0.6 + 0.5 * 0.5) / (128 * 3))
    critical = normal.inv_cdf(0.975)
    reference = (
        1
        - normal.cdf(critical - 0.1 / standard_error)
        + normal.cdf(-critical - 0.1 / standard_error)
    )
    return {
        "scope": "received independent two-group software control, not crossed-pilot power",
        "control_specification": spec,
        "control_result": report,
        "independent_large_sample_reference": reference,
        "reference_absolute_error": abs(row["estimated_power"] - reference),
        "existing_reference_tolerance": 0.025,
        "software_reference_passed": abs(row["estimated_power"] - reference) < 0.025
        and 0.035 < row["null"]["rejection_rate"] < 0.065,
        "prospective_specification_result": simulate_design_power(
            read_json(root / "benchmark/design/power-simulation.json")
        ),
        "prospective_power_qualified": False,
    }


def build_report(root: Path) -> dict:
    imported_sources = source_identity(root)
    before = bind_inputs(root)
    sources = {
        path: file_hash(root / path)
        for path in (
            "scripts/qualify_t09_analysis.py",
            "src/pelicanbench/prospective.py",
            "src/pelicanbench/crossed_candidate.py",
            "src/pelicanbench/crossed_scalable.py",
            "src/pelicanbench/io.py",
            "src/pelicanbench/pilot.py",
            "tests/test_power_simulation.py",
        )
    }
    result = {
        "schema_version": "pelicanbench.t09-analysis-qualification.v1",
        "source_hashes": sources,
        "frozen_inputs": before,
        "allocation": allocation_diagnostics(root),
        "pelicanmaxxing": index_controls(),
        "power": power_controls(root),
        "empirical_inputs_admitted": False,
        "independent_human_reproduction_complete": False,
        "confirmatory_eligible": False,
        "evidence_level": "E2",
    }
    result["source_hashes"].update(imported_sources)
    result["runtime"] = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "packages": {name: importlib.metadata.version(name) for name in ("numpy", "pydantic")},
        "project_lock_sha256": file_hash(root / "uv.lock"),
    }
    if before != bind_inputs(root) or any(
        file_hash(root / path) != digest for path, digest in sources.items()
    ):
        raise ValueError("source or frozen input changed during qualification")
    if imported_sources != source_identity(root):
        raise ValueError("imported sources changed during qualification")
    result["input_validation_passed"] = True
    result["scientific_acceptance_passed"] = False
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("qualification output must be new")
    report = build_report(Path(__file__).resolve().parents[1])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(
        json.dumps(
            {
                "output": str(args.output),
                "input_validation_passed": True,
                "scientific_acceptance_passed": False,
            }
        )
    )
    # A retained negative diagnostic is a successful execution, not scientific acceptance.
    return 0 if report["power"]["software_reference_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
