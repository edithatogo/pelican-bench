from __future__ import annotations

import json
import re
import runpy
import shutil
from pathlib import Path

import pytest

from pelicanbench.conductor_docs import (
    generated_documents,
    render_status,
    render_track_registry,
)
from pelicanbench.release_manifest import build_release_manifest
from pelicanbench.validation import (
    _validate_assurance,
    _validate_known_exploits,
    validate_repository,
)
from pelicanbench.workgraph import build_issue_manifest


def test_generated_conductor_views_and_issue_graph_are_current(root: Path):
    for path, expected in generated_documents(root).items():
        assert path.read_text(encoding="utf-8") == expected
    actual = json.loads((root / ".github/issues/manifest.json").read_text(encoding="utf-8"))
    expected = build_issue_manifest(
        root,
        generated_at=actual["generated_at"],
        preserve_numbers=True,
    )
    assert actual == expected
    assert len(actual["tracks"]) == 28
    assert sum(len(item["phases"]) for item in actual["tracks"]) == 112
    assert len(actual["release_blockers"]) == 5
    archived = next(item for item in actual["tracks"] if item["track_id"] == "T00")
    assert archived["path"] == "conductor/archive/t00-foundation-governance-and-conductor"
    registry = (root / "conductor/tracks.md").read_text(encoding="utf-8")
    assert "- [x] **T00:" in registry
    assert "(archive/t00-foundation-governance-and-conductor/index.md)" in registry
    assert "- [x] **T01:" in registry
    assert "(archive/t01-history-prior-art-source-registry-and-rights/index.md)" in registry


def test_release_manifest_records_assurance_work_graph_and_artifacts(root: Path, tmp_path: Path):
    artifact = tmp_path / "artifact.txt"
    artifact.write_text("pelican\n", encoding="utf-8")
    manifest = build_release_manifest(
        root,
        profile="v0.2-alpha",
        tag="not-a-real-tag",
        artifacts=(artifact,),
    )
    assert manifest["release"]["ready"] is True
    assert manifest["release"]["tag_points_at_head"] is False
    assert manifest["work_graph"]["work_package_count"] == 33
    assert manifest["work_graph"]["work_item_count"] == 178
    assert manifest["benchmark"]["task_count"] == 33
    assert manifest["artifacts"][0]["sha256"].startswith("sha256:")
    assert len(manifest["key_files"]) >= 6


@pytest.mark.parametrize(
    ("global_count", "embedded_count", "expected_packages", "expected_items"),
    [(0, 0, 0, 11), (2, 0, 2, 13), (0, 3, 3, 14), (2, 3, 5, 16)],
)
def test_work_item_totals_include_variable_nested_packages(
    tmp_path: Path,
    global_count: int,
    embedded_count: int,
    expected_packages: int,
    expected_items: int,
) -> None:
    project = tmp_path / "graph"
    project.mkdir()

    def write_json(relative: str, value: object) -> None:
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    for track_id, area, status in (
        ("T98", "tracks", "planned"),
        ("T99", "archive", "complete"),
    ):
        relative = f"conductor/{area}/{track_id.lower()}-fixture"
        metadata: dict[str, object] = {
            "track_id": track_id,
            "title": f"{track_id} fixture",
            "phase_status": dict.fromkeys(("P0", "P1", "P2", "P3"), status),
            "evidence_level": "E0",
        }
        if track_id == "T99" and embedded_count:
            metadata["work_packages"] = [
                {
                    "id": f"T99-P3-W{index + 1:02d}",
                    "title": f"Embedded package {index + 1}",
                    "phase": "P3",
                    "status": "complete",
                }
                for index in range(embedded_count)
            ]
        write_json(f"{relative}/metadata.json", metadata)
        (project / relative / "spec.md").write_text(
            "# Fixture\n\n## Overview\n\nA minimal work-graph fixture.\n", encoding="utf-8"
        )
    if global_count:
        write_json(
            "conductor/work-packages.json",
            {
                "packages": [
                    {
                        "id": f"T98-P1-W{index + 1:02d}",
                        "track_id": "T98",
                        "title": f"Global package {index + 1}",
                        "phase": "P1",
                        "status": "planned",
                    }
                    for index in range(global_count)
                ]
            },
        )
    write_json(
        "conductor/release-blockers.json",
        {
            "blockers": [
                {
                    "id": "RB-FIXTURE",
                    "title": "Fixture blocker",
                    "summary": "One blocker is counted independently of packages.",
                    "closure_criteria": [],
                }
            ]
        },
    )
    issue_manifest = build_issue_manifest(
        project, generated_at="2026-01-01T00:00:00Z", preserve_numbers=False
    )
    # Older serialized manifests can omit empty work-package arrays.
    for track in issue_manifest["tracks"]:
        for phase in track["phases"]:
            if not phase["work_packages"]:
                del phase["work_packages"]
    write_json(".github/issues/manifest.json", issue_manifest)
    write_json(
        "benchmark/assurance-case.json",
        {"release_profiles": {"fixture": {"required_claims": []}}, "claims": []},
    )
    write_json("benchmark/tasks/v1-pilot-commitment.json", {})
    write_json("benchmark/scorer-challenges/known-exploits.json", {"exploits": []})
    (project / "constraints").mkdir()
    (project / "constraints/reference-environment.txt").write_text("fixture\n", encoding="utf-8")
    (project / "pyproject.toml").write_text(
        '[project]\nname = "graph-fixture"\nversion = "0.0.0"\n', encoding="utf-8"
    )

    manifest = build_release_manifest(project, profile="fixture")

    assert manifest["work_graph"] == {
        "track_count": 2,
        "phase_count": 8,
        "work_package_count": expected_packages,
        "release_blocker_count": 1,
        "work_item_count": expected_items,
    }
    assert (
        "2 parent tracks + 8 phase issues + "
        f"{expected_packages} work-package issues + 1 release blockers = {expected_items}."
    ) in render_status(project)


def test_sbom_contains_source_and_dependency_relationships(root: Path):
    namespace = runpy.run_path(str(root / "scripts/generate_sbom.py"))
    document = namespace["build_sbom"]()
    package_ids = {item["SPDXID"] for item in document["packages"]}
    assert "SPDXRef-Package-pelicanbench" in package_ids
    assert "SPDXRef-Package-cairosvg" in package_ids
    assert document["files"]
    dependency_relationships = [
        item for item in document["relationships"] if item["relationshipType"] == "DEPENDS_ON"
    ]
    assert dependency_relationships
    assert all(
        item["spdxElementId"] == "SPDXRef-Package-pelicanbench" for item in dependency_relationships
    )


def _copy_repository(root: Path, destination: Path) -> Path:
    return Path(
        shutil.copytree(
            root,
            destination,
            ignore=shutil.ignore_patterns(
                ".git",
                ".venv",
                "venv",
                "node_modules",
                "artifacts",
                "runs",
                "__pycache__",
                ".pytest_cache",
                ".coverage",
                "coverage.xml",
            ),
        )
    )


def test_started_tracks_are_visible_even_when_parent_label_is_validated(root, tmp_path):
    project = _copy_repository(root, tmp_path / "repo")
    track = (
        project / "conductor/tracks/t23-ontology-empirical-and-namespace-acceptance/metadata.json"
    )
    value = json.loads(track.read_text())
    value["status"] = "validated"
    value["phase_status"] = {"P0": "complete", "P1": "complete", "P2": "complete", "P3": "planned"}
    track.write_text(json.dumps(value))
    assert "- [~] **T23:" in render_track_registry(project)
    value["phase_status"] = dict.fromkeys(("P0", "P1", "P2", "P3"), "planned")
    track.write_text(json.dumps(value))
    assert "- [ ] **T23:" in render_track_registry(project)


@pytest.mark.parametrize("incomplete", ["phase", "work-package"])
def test_archived_tracks_cannot_hide_open_acceptance_work(root, tmp_path, incomplete):
    project = _copy_repository(root, tmp_path / "repo")
    if incomplete == "phase":
        path = project / "conductor/archive/t00-foundation-governance-and-conductor/metadata.json"
        value = json.loads(path.read_text())
        value["phase_status"]["P3"] = "partial"
    else:
        path = project / "conductor/work-packages.json"
        value = json.loads(path.read_text())
        next(item for item in value["packages"] if item["id"] == "T00-P3-W01")["status"] = "blocked"
    path.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="archived track T00 has an incomplete"):
        build_issue_manifest(project)


def test_validation_rejects_stale_generated_views(root: Path, tmp_path: Path):
    project = _copy_repository(root, tmp_path / "repo")
    status = project / "conductor/status.md"
    status.write_text(status.read_text(encoding="utf-8") + "stale\n", encoding="utf-8")
    manifest_path = project / ".github/issues/manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["tracks"][0]["title"] = "stale"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    codes = {item.code for item in validate_repository(project)}
    assert "stale-conductor-view" in codes
    assert "stale-issue-manifest" in codes


def test_validation_rejects_retired_mypy_dependency(root: Path, tmp_path: Path):
    project = _copy_repository(root, tmp_path / "repo")
    pyproject = project / "pyproject.toml"
    text = pyproject.read_text(encoding="utf-8")
    pyproject.write_text(
        text.replace('  "ty>=0.0.74",', '  "ty>=0.0.74",\n  "mypy>=1.0",'),
        encoding="utf-8",
    )

    codes = {item.code for item in validate_repository(project)}

    assert "mypy-still-declared" in codes


def test_validation_rejects_inconsistent_blockers_and_broken_exploit_refs(
    root: Path, tmp_path: Path
):
    project = _copy_repository(root, tmp_path / "repo")
    blockers_path = project / "conductor/release-blockers.json"
    blockers = json.loads(blockers_path.read_text(encoding="utf-8"))
    blockers["blockers"][0]["status"] = "complete"
    blockers_path.write_text(json.dumps(blockers), encoding="utf-8")
    assurance_codes = {item.code for item in _validate_assurance(project)}
    assert "inconsistent-blocker-status" in assurance_codes

    registry_path = project / "benchmark/scorer-challenges/known-exploits.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry["exploits"][0]["regression_tests"] = ["tests/test_svg_scoring.py::test_does_not_exist"]
    registry_path.write_text(json.dumps(registry), encoding="utf-8")
    exploit_codes = {item.code for item in _validate_known_exploits(project)}
    assert "missing-exploit-test" in exploit_codes


def test_validation_requires_immutable_workflow_action_pins(root: Path, tmp_path: Path):
    project = _copy_repository(root, tmp_path / "repo")
    workflow = project / ".github/workflows/ci.yml"
    text = workflow.read_text(encoding="utf-8")
    text, replacements = re.subn(
        r"actions/checkout@[0-9a-f]{40}",
        "actions/checkout@v6",
        text,
        count=1,
    )
    assert replacements == 1, "the test must mutate one immutable checkout pin"
    workflow.write_text(text, encoding="utf-8")
    codes = {item.code for item in validate_repository(project)}
    assert "unpinned-workflow-action" in codes
