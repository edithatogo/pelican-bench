from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

from pelicanbench.cycling_cli import app
from pelicanbench.io import read_json, write_json

runner = CliRunner()


def test_cycling_cli_retains_failure_and_rejects_tampering_and_overwrite(tmp_path: Path) -> None:
    bundle = tmp_path / "attempt"
    bundle.mkdir()
    (bundle / "stderr.txt").write_text("Tool did not respond\n")
    declaration = write_json(
        tmp_path / "declaration.json",
        {
            "scenario_id": "beach-footpath",
            "media_stage": "video-3d",
            "condition_id": "threejs-video",
            "attempt_id": "failed-001",
            "attempt_status": "failed",
            "evidence_kind": "reference-fixture",
            "error": "Tool did not respond",
            "video": {},
            "runtime": {
                "application": "Three.js",
                "application_version": "unavailable",
                "control_method": "trusted-reference-code",
                "capture_method": "not-captured",
            },
        },
    )
    args = ["record", "--bundle", str(bundle), "--declaration", str(declaration)]
    assert runner.invoke(app, [*args, "--receipt", str(bundle / "receipt.json")]).exit_code == 2
    receipt = tmp_path / "receipt.json"
    result = runner.invoke(app, [*args, "--receipt", str(receipt)])
    assert result.exit_code == 0, result.output
    assert read_json(receipt)["valid"]
    assert read_json(receipt)["attempt_status"] == "failed"
    assert not read_json(receipt)["empirical_claim_permitted"]
    manifest = bundle / "cycling-submission.json"
    before = manifest.read_bytes()
    assert runner.invoke(app, args).exit_code == 2
    assert manifest.read_bytes() == before
    result = runner.invoke(app, ["verify", "--bundle", str(bundle)])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["receipt_id"] == read_json(receipt)["receipt_id"]
    (bundle / "stderr.txt").write_text("Replaced error\n")
    result = runner.invoke(app, ["verify", "--bundle", str(bundle)])
    assert result.exit_code == 1
    assert not json.loads(result.output)["valid"]


def test_cycling_pilot_retains_every_setting_when_3d_producers_are_missing(
    root: Path, tmp_path: Path
) -> None:
    output = tmp_path / "failed-pilot"
    command = [
        sys.executable,
        str(root / "scripts/run_cycling_reference_pilot.py"),
        "--output",
        str(output),
        "--node",
        str(tmp_path / "missing-node"),
        "--blender",
        str(tmp_path / "missing-blender"),
    ]
    result = subprocess.run(
        command, cwd=root, capture_output=True, text=True, timeout=30, check=False
    )
    assert result.returncode == 1, result.stdout + result.stderr
    summary = read_json(output / "pilot-receipt.json")
    assert not summary["passed"]
    assert summary["expected_bundles"] == summary["recorded_bundles"] == 12
    assert all(receipt["valid"] for receipt in summary["receipts"])
    assert sum(receipt["attempt_status"] == "success" for receipt in summary["receipts"]) == 4
    assert sum(receipt["attempt_status"] == "failed" for receipt in summary["receipts"]) == 8
    assert summary["primary_model_cells_executed"] == 0
    before = (output / "pilot-receipt.json").read_bytes()
    repeat = subprocess.run(
        command, cwd=root, capture_output=True, text=True, timeout=30, check=False
    )
    assert repeat.returncode == 2
    assert (output / "pilot-receipt.json").read_bytes() == before
