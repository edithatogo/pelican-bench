from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image
from typer.testing import CliRunner

from pelicanbench.adapters import OpenAICompatibleAdapter
from pelicanbench.cli import app
from pelicanbench.human_study import CalibrationSession
from pelicanbench.io import file_hash, read_json, write_json, write_jsonl

pytestmark = pytest.mark.e2e
RUNNER = CliRunner()


def test_readiness_command_reports_missing_inputs_without_provider_calls(
    root, tmp_path, monkeypatch
):
    def unexpected_call(*args, **kwargs):
        raise AssertionError("offline readiness invoked a provider")

    monkeypatch.setattr(OpenAICompatibleAdapter, "generate", unexpected_call)
    output = tmp_path / "readiness.json"
    result = RUNNER.invoke(
        app,
        [
            "model-qualification-readiness",
            "--root",
            str(root),
            "--checked-on",
            "2026-12-15",
            "--output",
            str(output),
        ],
    )
    assert result.exit_code == 0, result.output
    report = read_json(output)
    assert not report["ready"]
    assert report["executed_cells"] == 0
    assert len(report["models"]) == 7
    assert all(model["maximum_requests"] == 9 for model in report["models"])
    assert all("endpoint-missing" in model["blockers"] for model in report["models"])
    assert not report["production_eligible"]


def test_human_preparation_and_partial_return_commands(root: Path, tmp_path: Path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    candidates = []
    artifacts = []
    for index in range(2):
        identifier = f"synthetic-artifact-{index}"
        image = source / f"{identifier}.png"
        Image.new("RGB", (8, 8), (40 + index * 90, 80, 50)).save(image)
        candidates.append(
            {
                "artifact_id": identifier,
                "task_id": "synthetic-task",
                "scenario_id": "synthetic-scene",
                "model_id": f"synthetic-model-{index}",
                "interface_stratum": "svg",
                "automatic_score": 0.5,
                "judge_disagreement": 0.2,
                "valid": True,
                "animal_id": "pelican",
            }
        )
        artifacts.append(
            {
                "artifact_id": identifier,
                "task_id": "synthetic-task",
                "path": image.name,
                "sha256": file_hash(image),
                "byte_length": image.stat().st_size,
                "media_type": "image/png",
                "prompt": "Synthetic pelican task for CLI testing.",
            }
        )
    candidate_path = write_jsonl(tmp_path / "candidates.jsonl", candidates)
    artifact_path = write_json(
        tmp_path / "artifacts.json", {"schema_version": "1.0.0", "artifacts": artifacts}
    )
    bundle = tmp_path / "prepared"
    arguments = [
        "plan-human-calibration-study",
        "--root",
        str(root),
        "--candidates",
        str(candidate_path),
        "--artifact-manifest",
        str(artifact_path),
        "--artifact-root",
        str(source),
        "--output",
        str(bundle),
        "--study-id",
        "synthetic-cli-study",
        "--consent-version",
        "fixture-consent-v1",
    ]
    monkeypatch.delenv("PB_STUDY_BLINDING_KEY", raising=False)
    missing = RUNNER.invoke(app, arguments)
    assert missing.exit_code == 2
    assert not bundle.exists()
    key = "synthetic-key-for-tests-do-not-use-in-a-real-study"
    monkeypatch.setenv("PB_STUDY_BLINDING_KEY", key)
    prepared = RUNNER.invoke(app, arguments)
    assert prepared.exit_code == 0, prepared.output
    summary = json.loads(prepared.output)
    assert summary["counts"]["selected_artifacts"] == 2
    assert not summary["collection_authorized"]
    assert "candidate-count-below-study-target" in summary["blockers"]
    assert key not in prepared.output
    plan = read_json(bundle / "restricted/study-plan.json")
    assignment = next(
        item
        for item in plan["assignments"]
        if item["panel"] == "illustration" and not item["repeat_of"]
    )
    response = {
        "animal_defects": "synthetic answer",
        "object_defects": "synthetic answer",
        "interaction_defects": "synthetic answer",
        "animal_rating_1_to_5": 3,
        "object_rating_1_to_5": 3,
        "interaction_rating_1_to_5": 3,
        "criterion_confidence": 50,
    }
    session = CalibrationSession(
        assignment["assignment_id"], assignment["artifact_id"], tuple(assignment["stages"])
    )
    row = {
        "assignment_id": assignment["assignment_id"],
        "artifact_id": assignment["artifact_id"],
        "panel": "illustration",
        "consent_version": "fixture-consent-v1",
        "rater_hash": "a" * 64,
        "stage": "prompt-aware-criteria",
        "response": response,
        "receipt": session.submit("prompt-aware-criteria", response).as_dict(),
    }
    returned = write_jsonl(tmp_path / "returned.jsonl", [row])
    output = tmp_path / "return-validation.json"
    result = RUNNER.invoke(
        app,
        [
            "validate-human-calibration-returns",
            "--source",
            str(returned),
            "--bundle",
            str(bundle),
            "--expected-manifest-hash",
            summary["manifest_hash"],
            "--output",
            str(output),
        ],
    )
    assert result.exit_code == 0, result.output
    validation = read_json(output)
    assert validation["valid"] and not validation["complete"]
    assert validation["records_received"] == 1
    assert not validation["empirical_release_claim_permitted"]
