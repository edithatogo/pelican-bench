"""Synthetic tests of receipt validation; these are not human study evidence."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pelicanbench.io import content_hash, file_hash, read_json, write_json, write_jsonl
from pelicanbench.judge_calibration import evaluate_judge_panel
from pelicanbench.render import render_svg
from pelicanbench.scoring import score_svg
from pelicanbench.semantic import (
    EnsembleSemanticAssessor,
    JudgeAnswer,
    VerifiedCalibrationReceipt,
    build_semantic_assessment,
    questions_for_task,
    verify_calibration_receipt,
)


def _bundle(root: Path, task):
    """Create an isolated synthetic representation of the reviewed-file contract."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "protocol.txt").write_text("unit-test protocol\n")
    (root / "rubric.txt").write_text("unit-test rubric\n")
    rows = [
        {
            "judge_id": "study/judge",
            "judge_revision": "revision-1",
            "human_agreement": 0.9,
            "schema_valid": True,
            "output_complete": True,
            "source_independent": True,
            "task_correct": True,
            "prompt_leakage": False,
        }
    ]
    write_jsonl(root / "observations.jsonl", rows)

    def evidence(name):
        path = root / name
        return {"path": name, "sha256": file_hash(path), "bytes": path.stat().st_size}

    protocol = evidence("protocol.txt")
    rubric = evidence("rubric.txt")
    observations = evidence("observations.jsonl")
    write_json(
        root / "approval.json",
        {
            "decision": "approve-empirical-calibration",
            "approved_by": "unit-test-reviewer",
            "approved_at": "2026-12-15T00:00:00+00:00",
            "calibration_version": "calibration-1",
            "benchmark_release": task.benchmark_release,
            "scorer_version": "svg-multilayer/0.2.0",
            "judge_revisions": [["study/judge", "revision-1"]],
            "protocol_sha256": protocol["sha256"],
            "rubric_sha256": rubric["sha256"],
            "observations_sha256": observations["sha256"],
        },
    )
    receipt = {
        "schema_version": "1.0.0",
        "evidence_context": "empirical-human-calibration",
        "calibration_version": "calibration-1",
        "benchmark_release": task.benchmark_release,
        "scorer_version": "svg-multilayer/0.2.0",
        "judges": [{"judge_id": "study/judge", "judge_revision": "revision-1"}],
        "protocol": protocol,
        "rubric": rubric,
        "observations": observations,
        "approval": evidence("approval.json"),
        "observation_hash": content_hash(rows),
    }
    path = write_json(root / "receipt.json", receipt)
    return path, file_hash(path), rows


def test_verified_receipt_binds_score_and_judge_observations(heritage, valid_svg, tmp_path):
    path, expected, rows = _bundle(tmp_path, heritage)
    verified = verify_calibration_receipt(tmp_path, path, expected_receipt_hash=expected)
    rendered = render_svg(valid_svg)
    answers = [
        JudgeAnswer(q.question_id, 1, "controlled test response", "study/judge", "revision-1")
        for q in questions_for_task(heritage)
    ]
    assessment = build_semantic_assessment(
        heritage, rendered, answers, method="visual-judge", verified_calibration=verified
    )
    scored = score_svg(
        heritage,
        valid_svg,
        submission_id="test",
        semantic_assessment=assessment,
        rendered=rendered,
        verified_calibration=verified,
    )
    assert scored.evidence_level == "E3"
    assert scored.calibration_receipt_hash == expected
    assert assessment.calibration_receipt_hash == expected
    report = evaluate_judge_panel(
        rows,
        {"minimum_human_agreement": 0.8},
        require_empirical=True,
        verified_calibration=verified,
    )
    assert report["panel_empirically_qualified"]
    assert report["empirical_release_claim_permitted"]
    assert report["calibration_receipt_hash"] == expected
    changed = [{**rows[0], "human_agreement": 1.0}]
    assert not evaluate_judge_panel(
        changed,
        {"minimum_human_agreement": 0.8},
        require_empirical=True,
        verified_calibration=verified,
    )["panel_qualified"]
    assert (
        score_svg(
            heritage,
            valid_svg,
            submission_id="test",
            semantic_assessment=assessment,
            rendered=rendered,
        ).evidence_level
        == "E2"
    )
    assert (
        score_svg(
            heritage,
            valid_svg,
            submission_id="test",
            semantic_assessment=assessment,
            rendered=rendered,
            verified_calibration=verified,
            scorer_version="different-scorer",
        ).evidence_level
        == "E2"
    )


@pytest.mark.parametrize(
    "method,judge_revision", [("fixture-assertion", "revision-1"), ("visual-judge", "revision-2")]
)
def test_receipt_cannot_promote_fixture_or_changed_judge(
    heritage, valid_svg, tmp_path, method, judge_revision
):
    path, expected, _ = _bundle(tmp_path, heritage)
    verified = verify_calibration_receipt(tmp_path, path, expected_receipt_hash=expected)
    rendered = render_svg(valid_svg)
    assessment = build_semantic_assessment(
        heritage,
        rendered,
        [
            JudgeAnswer(q.question_id, 1, "controlled", "study/judge", judge_revision)
            for q in questions_for_task(heritage)
        ],
        method=method,
        verified_calibration=verified,
    )
    assert (
        score_svg(
            heritage,
            valid_svg,
            submission_id="test",
            semantic_assessment=assessment,
            rendered=rendered,
            verified_calibration=verified,
        ).evidence_level
        == "E2"
    )


def test_receipt_requires_external_anchor_and_intact_evidence(heritage, tmp_path):
    path, expected, _ = _bundle(tmp_path, heritage)
    with pytest.raises(ValueError, match="independently approved"):
        verify_calibration_receipt(tmp_path, path, expected_receipt_hash="sha256:" + "0" * 64)
    (tmp_path / "rubric.txt").write_text("changed")
    with pytest.raises(ValueError, match="evidence has changed"):
        verify_calibration_receipt(tmp_path, path, expected_receipt_hash=expected)


@pytest.mark.parametrize(
    "change", ["outside-root", "fixture-judge", "observations", "approval", "reviewer", "time"]
)
def test_receipt_rejects_unbound_or_inadmissible_sources(heritage, tmp_path, change):
    root = tmp_path / "bundle"
    path, _, _ = _bundle(root, heritage)
    receipt = read_json(path)
    if change == "outside-root":
        (tmp_path / "external.txt").write_text("outside")
        receipt["rubric"]["path"] = "../external.txt"
    elif change == "fixture-judge":
        receipt["judges"][0]["judge_id"] = "fixture/not-empirical"
    elif change == "observations":
        receipt["observation_hash"] = "sha256:" + "0" * 64
    else:
        approval_path = root / "approval.json"
        approval = read_json(approval_path)
        key = {"approval": "decision", "reviewer": "approved_by", "time": "approved_at"}[change]
        approval[key] = {"approval": "pending", "reviewer": "", "time": "2026-12-15T00:00:00"}[
            change
        ]
        write_json(approval_path, approval)
        receipt["approval"].update(
            sha256=file_hash(approval_path), bytes=approval_path.stat().st_size
        )
    write_json(path, receipt)
    with pytest.raises(ValueError):
        verify_calibration_receipt(root, path, expected_receipt_hash=file_hash(path))


def test_verified_type_cannot_be_created_from_an_unverified_record(heritage, tmp_path):
    path, expected, _ = _bundle(tmp_path, heritage)
    verified = verify_calibration_receipt(tmp_path, path, expected_receipt_hash=expected)
    with pytest.raises(ValueError, match="verify_calibration_receipt"):
        VerifiedCalibrationReceipt(expected, verified.record, object())


def test_ensemble_carries_receipt_reference_without_embedding_evidence(
    heritage, valid_svg, tmp_path
):
    path, expected, _ = _bundle(tmp_path, heritage)
    verified = verify_calibration_receipt(tmp_path, path, expected_receipt_hash=expected)

    class Judge:
        judge_id = "study/judge"
        judge_revision = "revision-1"

        def answer(self, *, image, question):
            return JudgeAnswer(
                question.question_id, 1, "controlled", self.judge_id, self.judge_revision
            )

    assessment = EnsembleSemanticAssessor((Judge(),), verified_calibration=verified).assess(
        heritage, render_svg(valid_svg)
    )
    assert assessment.calibration_receipt_hash == expected
    assert assessment.calibration_version == "calibration-1"
    assert "approved_by" not in json.dumps(assessment.model_dump(mode="json"))
    assert (
        score_svg(
            heritage,
            valid_svg,
            submission_id="test",
            semantic_assessment=assessment,
            verified_calibration=verified,
        ).evidence_level
        == "E2"
    )  # Member approval does not approve the aggregate identity.
