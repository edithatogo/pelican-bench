from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from pelicanbench.candidate import (
    candidate_commitment_payload,
    resolve_canary_tasks,
    validate_candidate,
)
from pelicanbench.io import read_jsonl, write_jsonl
from pelicanbench.pilot import load_tasks

ROOT = Path(__file__).parents[2]


def test_candidate_is_factorially_balanced_committed_and_empirically_bridged() -> None:
    report = validate_candidate(ROOT)
    assert report.passed, report.as_dict()
    assert report.task_count == 113
    assert report.scenario_count == 81
    assert report.prompt_count == 113
    assert report.canary_count == 9
    assert report.panel_counts == {
        "castillo-2026-factorial-bridge": 48,
        "heritage-anchor": 1,
        "pelicanbench-interface-confirmatory-v1": 64,
    }
    assert report.empirical_exact_prompt_coverage == 1.0


def test_candidate_commitment_payload_matches_checked_file() -> None:
    actual = candidate_commitment_payload(ROOT)
    expected = json.loads(
        (ROOT / "benchmark/tasks/v1-candidate-commitment.json").read_text(encoding="utf-8")
    )
    assert actual == expected


def test_canary_selectors_fail_closed_on_ambiguous_or_repeated_resolution() -> None:
    tasks = load_tasks(ROOT / "benchmark/tasks/v1-candidate.jsonl")
    with pytest.raises(ValueError, match="exactly one"):
        resolve_canary_tasks(tasks, [{"panel_id": "pelicanbench-interface-confirmatory-v1"}])
    with pytest.raises(ValueError, match="unique tasks"):
        resolve_canary_tasks(
            tasks,
            [
                {"task_id": "pb:heritage-pelican-bike-v1"},
                {"task_id": "pb:heritage-pelican-bike-v1"},
            ],
        )


@pytest.fixture
def candidate_root(tmp_path: Path) -> Path:
    for relative in (
        "benchmark/tasks/v1-candidate.jsonl",
        "benchmark/tasks/v1-candidate-design.json",
        "benchmark/tasks/v1-candidate-commitment.json",
        "benchmark/tasks/v1-candidate-canary.jsonl",
        "data/derived/castillo-2026-prompt-corpus.jsonl",
        "benchmark/evidence/snapshots/prospective-pilot-plan.json",
    ):
        source = ROOT / relative
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    return tmp_path


def test_candidate_validator_detects_tampered_task_commitment(candidate_root: Path) -> None:
    commitment = json.loads(
        (candidate_root / "benchmark/tasks/v1-candidate-commitment.json").read_text(
            encoding="utf-8"
        )
    )
    commitment["commitment"] = "sha256:" + "0" * 64
    (candidate_root / "benchmark/tasks/v1-candidate-commitment.json").write_text(
        json.dumps(commitment), encoding="utf-8"
    )
    report = validate_candidate(candidate_root)
    assert not report.passed
    assert "task-commitment-mismatch" in {item.code for item in report.findings}


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("prompt", "Generate an SVG of an animal."),
        ("relations", []),
        ("metadata", {"interface_stratum": "unassigned"}),
        ("public", False),
        ("difficulty", 5),
        ("seed", 1),
        ("references", ["synthetic-reference"]),
    ],
)
def test_noncanary_content_must_match_the_frozen_prospective_input(
    candidate_root: Path, field: str, replacement: object
) -> None:
    path = candidate_root / "benchmark/tasks/v1-candidate.jsonl"
    rows = read_jsonl(path)
    canary_ids = {
        task.task_id
        for task in load_tasks(candidate_root / "benchmark/tasks/v1-candidate-canary.jsonl")
    }
    row = next(
        row
        for row in rows
        if row["metadata"]["panel_role"] == "primary-confirmatory"
        and row["task_id"] not in canary_ids
    )
    if field == "metadata":
        row[field] = {**row[field], **replacement}
    else:
        row[field] = replacement
    write_jsonl(path, rows)

    # Stable identity tuples and canary rows alone do not bind non-canary content.
    assert candidate_commitment_payload(candidate_root) == candidate_commitment_payload(ROOT)
    report = validate_candidate(candidate_root)
    assert not report.passed
    assert {finding.code for finding in report.findings} == {"task-content-mismatch"}


@pytest.mark.parametrize("field", ["task_set_hash", "task_identity_commitment"])
@pytest.mark.parametrize("missing", [False, True])
def test_candidate_requires_matching_prospective_binding(
    candidate_root: Path, field: str, missing: bool
) -> None:
    path = candidate_root / "benchmark/evidence/snapshots/prospective-pilot-plan.json"
    plan = json.loads(path.read_text(encoding="utf-8"))
    if missing:
        del plan[field]
    else:
        plan[field] = "sha256:" + "0" * 64
    path.write_text(json.dumps(plan), encoding="utf-8")
    report = validate_candidate(candidate_root)
    assert not report.passed
    assert {finding.code for finding in report.findings} == {
        "task-content-mismatch" if field == "task_set_hash" else "prospective-identity-mismatch"
    }


@pytest.mark.parametrize("contents", [None, "{", "[]"])
def test_unavailable_prospective_snapshot_is_a_validation_finding(
    candidate_root: Path, contents: str | None
) -> None:
    path = candidate_root / "benchmark/evidence/snapshots/prospective-pilot-plan.json"
    if contents is None:
        path.unlink()
    else:
        path.write_text(contents, encoding="utf-8")
    report = validate_candidate(candidate_root)
    assert not report.passed
    assert {finding.code for finding in report.findings} == {"prospective-plan-unavailable"}
