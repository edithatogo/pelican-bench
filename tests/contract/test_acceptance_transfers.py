from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract

EXPECTED_TRANSFERS = {
    "T02": "T22",
    "T03": "T23",
    "T04": "T24",
    "T05": "T25",
    "T11": "T26",
    "T18": "T27",
}


def test_approved_engineering_archives_retain_every_unfinished_requirement(root: Path):
    transfer = json.loads((root / "conductor/acceptance-transfers.json").read_text())
    assert transfer["requirements_waived"] is False
    assert transfer["evidence_levels_promoted"] is False
    assert {
        row["original_track_id"]: row["successor_track_id"] for row in transfer["transfers"]
    } == EXPECTED_TRANSFERS
    packages = json.loads((root / "conductor/work-packages.json").read_text())["packages"]
    for row in transfer["transfers"]:
        archived = root / row["archived_path"]
        successor = root / row["successor_path"]
        original = json.loads((archived / "metadata.json").read_text())
        active = json.loads((successor / "metadata.json").read_text())
        assert archived.parent.name == "archive" and successor.parent.name == "tracks"
        assert set(original["phase_status"].values()) == {"complete"}
        assert active["phase_status"]["P3"] != "complete"
        assert (
            original["evidence_level"] == active["evidence_level"] == row["original_evidence_level"]
        )
        assert original["acceptance_successor"]["track_id"] == active["track_id"]
        assert active["engineering_predecessor"]["track_id"] == original["track_id"]
        plan = (successor / "plan.md").read_text()
        for inherited in row["inherited_sources"]:
            payload = (root / inherited["retained_path"]).read_bytes()
            assert "sha256:" + hashlib.sha256(payload).hexdigest() == inherited["sha256"]
        for task in row["original_incomplete_plan_tasks"]:
            assert task in plan
        for task in row["conditional_spec_tasks"]:
            assert task in plan
        for carried in row["work_packages"]:
            current = next(item for item in packages if item["id"] == carried["successor_id"])
            assert current["acceptance_criteria"] == carried["original_acceptance_criteria"]
            assert current["status"] != "complete"
            assert current["track_id"] == active["track_id"]
            assert not any(item["id"] == carried["original_id"] for item in packages)
        assert "engineering scope" in (archived / "spec.md").read_text().lower()
        assert "scientific" in (archived / "plan.md").read_text().lower()


def test_acceptance_transfer_keeps_detailed_protocol_and_conditional_obligations(root: Path):
    serde = next((root / "conductor/tracks").glob("t22-*/plan.md")).read_text()
    corpus = next((root / "conductor/tracks").glob("t24-*/plan.md")).read_text()
    assert "At a real Rust benchmark-runner/API input/output boundary" in serde
    assert "Record a no-go without creating a new dependency if no consumer exists" in serde
    for requirement in (
        "100 double-annotated documents",
        "exact and relaxed span matching",
        "per-class support",
        "inter-annotator agreement",
        "held-out",
        "human-reviewed",
    ):
        assert requirement in corpus


def test_archive_handoff_does_not_change_release_blocker_criteria_or_states(root: Path):
    transfer = json.loads((root / "conductor/acceptance-transfers.json").read_text())
    current = json.loads((root / "conductor/release-blockers.json").read_text())["blockers"]
    assert len(current) == len(transfer["release_blocker_baseline"]) == 5
    for old in transfer["release_blocker_baseline"]:
        new = next(item for item in current if item["id"] == old["id"])
        assert new["status"] == old["status"]
        assert new["evidence_level"] == old["evidence_level"]
        assert new["closure_criteria"] == old["closure_criteria"]
        assert set(new["linked_tracks"]) >= set(old["linked_tracks"])
