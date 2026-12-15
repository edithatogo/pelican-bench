"""Acceptance handoffs link their own record without changing legacy issue bodies."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pelicanbench.workgraph import build_issue_manifest

pytestmark = pytest.mark.contract

CUSTOM_RECORD = "conductor/acceptance-transfers-t00-t20-20261215.json"
LEGACY_LINK = "[`acceptance-transfers.json`](../blob/main/conductor/acceptance-transfers.json)"


@pytest.fixture
def transfer_project(tmp_path: Path) -> Path:
    for track_id, area, relation, other, other_area, state in (
        ("T98", "archive", "acceptance_successor", "T99", "tracks", "complete"),
        ("T99", "tracks", "engineering_predecessor", "T98", "archive", "planned"),
    ):
        directory = tmp_path / f"conductor/{area}/{track_id.lower()}-fixture"
        directory.mkdir(parents=True)
        metadata = {
            "track_id": track_id,
            "title": f"{track_id} fixture",
            "phase_status": dict.fromkeys(("P0", "P1", "P2", "P3"), state),
            relation: {
                "track_id": other,
                "path": f"conductor/{other_area}/{other.lower()}-fixture",
            },
        }
        (directory / "metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
        (directory / "spec.md").write_text(
            "# Fixture\n\n## Overview\n\nA synthetic acceptance handoff.\n", encoding="utf-8"
        )
    (tmp_path / "conductor/release-blockers.json").write_text('{"blockers":[]}\n')
    return tmp_path


def set_record(project: Path, value: object) -> None:
    for path in (project / "conductor").glob("*/*/metadata.json"):
        metadata = json.loads(path.read_text(encoding="utf-8"))
        metadata["acceptance_transfer_record"] = value
        path.write_text(json.dumps(metadata), encoding="utf-8")


def manifest(project: Path) -> dict:
    return build_issue_manifest(
        project, generated_at="2026-12-15T00:00:00Z", preserve_numbers=False
    )


def test_legacy_transfer_record_keeps_default_issue_bodies(transfer_project: Path) -> None:
    undeclared = manifest(transfer_project)
    set_record(transfer_project, "conductor/acceptance-transfers.json")
    assert manifest(transfer_project) == undeclared
    for track in undeclared["tracks"]:
        for body in (track["parent_body"], *(phase["body"] for phase in track["phases"])):
            assert LEGACY_LINK in body


def test_existing_approved_transfer_issue_bodies_remain_unchanged(root: Path) -> None:
    retained = json.loads((root / ".github/issues/manifest.json").read_text(encoding="utf-8"))
    actual = build_issue_manifest(root, generated_at=retained["generated_at"])
    approved = {"T02", "T03", "T04", "T05", "T11", "T18", "T22", "T23", "T24", "T25", "T26", "T27"}
    previous = {track["track_id"]: track for track in retained["tracks"]}
    for track in actual["tracks"]:
        if track["track_id"] in approved:
            original = previous[track["track_id"]]
            assert track["parent_body"] == original["parent_body"]
            assert track["phases"] == original["phases"]


def test_both_transfer_directions_link_declared_record_in_every_issue(
    transfer_project: Path,
) -> None:
    set_record(transfer_project, CUSTOM_RECORD)
    link = f"[`{Path(CUSTOM_RECORD).name}`](../blob/main/{CUSTOM_RECORD})"
    tracks = manifest(transfer_project)["tracks"]
    assert len(tracks) == 2
    for track in tracks:
        for body in (track["parent_body"], *(phase["body"] for phase in track["phases"])):
            assert link in body
            assert LEGACY_LINK not in body


@pytest.mark.parametrize(
    "value",
    [
        None,
        42,
        {},
        "",
        "/conductor/acceptance-transfers.json",
        "../conductor/acceptance-transfers.json",
        "conductor/../acceptance-transfers.json",
        "conductor\\acceptance-transfers.json",
        "conductor/acceptance-transfers_nested.json",
        "conductor/acceptance-transfers-UPPER.json",
        "conductor/acceptance-transfers.json/subpath",
        "conductor/acceptance-transfers.json?query",
        "conductor/acceptance-transfers.txt",
        "conductor/acceptance-transfers-é.json",
        "conductor/acceptance-transfers.json\n",
        "conductor/acceptance-transfers.json)(https://example.invalid)",
        "conductor/acceptance-transfers-`injected`.json",
    ],
)
def test_invalid_transfer_record_is_rejected(transfer_project: Path, value: object) -> None:
    set_record(transfer_project, value)
    with pytest.raises(ValueError, match="acceptance_transfer_record"):
        manifest(transfer_project)
