from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from pelicanbench.cli import app
from pelicanbench.io import write_json, write_jsonl


def test_sensitivity_cli_requires_data_and_preserves_diagnostic_boundary(tmp_path: Path):
    runner = CliRunner()
    assert runner.invoke(app, ["analyse-judge-sensitivity"]).exit_code != 0
    panel = {
        "judges": [
            {"judge_id": name, "family": name, "roles": ["quality"]}
            for name in ("fixture-a", "fixture-b")
        ]
    }
    manifest = {
        "canaries": [
            {
                "canary_id": artifact,
                "artifact_id": artifact,
                "task_id": "task",
                "applicable_roles": ["quality"],
            }
            for artifact in ("good", "bad")
        ],
        "prespecified_ordering_checks": [
            {"check_id": "quality", "better_canary_id": "good", "worse_canary_id": "bad"}
        ],
    }
    source = tmp_path / "scores.jsonl"
    write_jsonl(
        source,
        [
            {
                "judge_id": judge["judge_id"],
                "judge_revision": "fixture-v1",
                "role": "quality",
                "dimension": "overall",
                "task_id": "task",
                "artifact_id": artifact,
                "score": score,
            }
            for judge in panel["judges"]
            for artifact, score in (("good", 0.9), ("bad", 0.2))
        ],
    )
    write_json(tmp_path / "panel.json", panel)
    write_json(tmp_path / "canaries.json", manifest)
    output = tmp_path / "report.json"
    arguments = [
        "analyse-judge-sensitivity",
        "--source",
        str(source),
        "--root",
        str(tmp_path),
        "--panel",
        "panel.json",
        "--canary-manifest",
        "canaries.json",
        "--bootstrap-samples",
        "100",
        "--output",
        str(output),
    ]
    result = runner.invoke(app, arguments)
    assert result.exit_code == 0, result.output
    report = json.loads(output.read_text())
    assert report["strata"][0]["ordering_passed"]
    assert report["evidence_level"] == "E2"
    assert not report["empirical_release_claim_permitted"]
    assert not report["production_eligible"]

    original = output.read_bytes()
    write_jsonl(source, [{"judge_id": "unknown"}])
    invalid = runner.invoke(app, arguments)
    assert invalid.exit_code != 0
    assert "declared judge" in invalid.output
    assert output.read_bytes() == original
