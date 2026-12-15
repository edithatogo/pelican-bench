from __future__ import annotations

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract


def test_cycling_catalogue_preserves_the_primary_matrix_and_evidence_boundaries(root: Path) -> None:
    catalogue = json.loads(
        (root / "benchmark/experiments/cycling-context-v1.json").read_text(encoding="utf-8")
    )
    scenario_ids = {
        "beach-footpath",
        "velodrome",
        "enduro-world-championships",
        "belgian-cobbled-classic",
    }
    media_by_condition = {
        "svg-code": "static-2d",
        "penpot-app": "static-2d",
        "threejs-code": "static-3d",
        "blender-app": "static-3d",
        "threejs-video": "video-3d",
        "blender-app-video": "video-3d",
    }
    assert catalogue["experiment_id"] == "pelican-cycling-context/0.1"
    assert catalogue["inherits_experiment_id"] == "pelican-four-stage/0.1"
    assert len(catalogue["scenarios"]) == len(scenario_ids) == 4
    assert {item["scenario_id"] for item in catalogue["scenarios"]} == scenario_ids
    assert len(catalogue["conditions"]) == len(media_by_condition) == 6
    assert {
        item["condition_id"]: item["media_stage"] for item in catalogue["conditions"]
    } == media_by_condition

    cells = catalogue["primary_cells"]
    assert len(cells) == catalogue["primary_cell_count"] == 24
    assert len({cell["cell_id"] for cell in cells}) == len(cells)
    assert {(cell["scenario_id"], cell["condition_id"]) for cell in cells} == {
        (scenario, condition) for scenario in scenario_ids for condition in media_by_condition
    }
    assert all(cell["media_stage"] == media_by_condition[cell["condition_id"]] for cell in cells)
    pairs = {
        scenario: {cell["pair_id"] for cell in cells if cell["scenario_id"] == scenario}
        for scenario in scenario_ids
    }
    assert all(len(values) == 1 and all(values) for values in pairs.values())
    assert len(set.union(*pairs.values())) == 4

    nonprimary_ids = {
        item["condition_id"]
        for group in ("supplementary_conditions", "diagnostic_reference_producers")
        for item in catalogue[group]
    }
    assert not nonprimary_ids.intersection(media_by_condition)
    assert all(
        item["included_in_primary_count"] is False for item in catalogue["supplementary_conditions"]
    )
    assert all(
        item["primary_model_condition"] is False and item["application_qualified"] is False
        for item in catalogue["diagnostic_reference_producers"]
    )
    source_ids = {source["source_id"] for source in catalogue["sources"]}
    assert len(source_ids) == len(catalogue["sources"])
    assert all(set(item["source_ids"]) <= source_ids for item in catalogue["scenarios"])
    assert catalogue["model_execution_enabled"] is False
    assert catalogue["empirical_claim_permitted"] is False
