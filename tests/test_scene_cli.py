from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

from pelicanbench.cli import app

runner = CliRunner()


def failed_attempt_arguments(tmp_path: Path) -> list[str]:
    bundle = tmp_path / "attempt"
    bundle.mkdir()
    (bundle / "stderr.txt").write_text("Application timed out\n")
    runtime = tmp_path / "runtime.json"
    runtime.write_text(
        json.dumps(
            {
                "application": "Three.js",
                "application_version": "fixture-only",
                "control_method": "trusted-reference-code",
                "capture_method": "not-rendered",
            }
        )
    )
    return [
        "scene",
        "record",
        "--bundle",
        str(bundle),
        "--runtime",
        str(runtime),
        "--condition",
        "threejs-code",
        "--attempt",
        "failed-reference-001",
        "--evidence",
        "reference-fixture",
        "--error",
        "Application timed out",
    ]


def test_failed_attempt_remains_verifiable_and_tampering_fails(tmp_path: Path) -> None:
    args = failed_attempt_arguments(tmp_path)
    receipt = tmp_path / "receipt.json"
    result = runner.invoke(app, [*args, "--receipt", str(receipt)])
    assert result.exit_code == 0, result.output
    recorded = json.loads(receipt.read_text())
    assert recorded["attempt_status"] == "failed"
    assert recorded["valid"]
    assert not recorded["empirical_claim_permitted"]
    assert not recorded["application_qualified"]
    bundle = tmp_path / "attempt"
    result = runner.invoke(app, ["scene", "verify", "--bundle", str(bundle)])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["receipt_id"] == recorded["receipt_id"]
    (bundle / "stderr.txt").write_text("Replaced error message\n")
    result = runner.invoke(app, ["scene", "verify", "--bundle", str(bundle)])
    assert result.exit_code == 1
    assert not json.loads(result.output)["valid"]


def test_record_cannot_replace_attempt_or_place_receipt_inside_it(tmp_path: Path) -> None:
    args = failed_attempt_arguments(tmp_path)
    bundle = tmp_path / "attempt"
    result = runner.invoke(app, [*args, "--receipt", str(bundle / "receipt.json")])
    assert result.exit_code == 2
    assert "outside the immutable bundle" in result.output
    assert not (bundle / "scene-submission.json").exists()
    assert runner.invoke(app, args).exit_code == 0
    before = (bundle / "scene-submission.json").read_bytes()
    result = runner.invoke(app, args)
    assert result.exit_code == 2
    assert (bundle / "scene-submission.json").read_bytes() == before


def test_record_rejects_symlink_and_invalid_runtime_before_sealing(tmp_path: Path) -> None:
    args = failed_attempt_arguments(tmp_path)
    bundle = tmp_path / "attempt"
    (bundle / "linked.txt").symlink_to(tmp_path / "runtime.json")
    assert runner.invoke(app, args).exit_code == 2
    (bundle / "linked.txt").unlink()
    (tmp_path / "runtime.json").write_text('{"application": "Three.js"}')
    assert runner.invoke(app, args).exit_code == 2
    assert not (bundle / "scene-submission.json").exists()
    (bundle / "stderr.txt").unlink()
    bundle.rmdir()
    assert runner.invoke(app, args).exit_code == 2


def test_reference_pilot_retains_all_attempts_when_producers_are_missing(
    tmp_path: Path, root: Path
) -> None:
    output = tmp_path / "failed-pilot"
    result = subprocess.run(
        [
            sys.executable,
            str(root / "scripts/run_scene_reference_pilot.py"),
            "--output",
            str(output),
            "--node",
            str(tmp_path / "missing-node"),
            "--blender",
            str(tmp_path / "missing-blender"),
        ],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    summary = json.loads((output / "pilot-receipt.json").read_text())
    assert not summary["passed"]
    assert summary["recorded_bundles"] == summary["expected_bundles"] == 5
    assert len(summary["receipts"]) == 5
    assert all(receipt["valid"] for receipt in summary["receipts"])
    assert all(receipt["attempt_status"] == "failed" for receipt in summary["receipts"])
    assert not summary["application_qualified"]
    assert not summary["empirical_claim_permitted"]
