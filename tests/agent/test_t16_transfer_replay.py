"""T16 fixture qualification; these scripts are not learned model policies."""

from __future__ import annotations

import copy
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from pelicanbench.io import read_json, write_json

pytestmark = pytest.mark.agent
ROOT = Path(__file__).resolve().parents[2]
TRACK = ROOT / "conductor/tracks/t16-trajectories-self-learning-and-skill-acquisition"


@pytest.fixture
def replay(tmp_path_factory: pytest.TempPathFactory):
    # The frozen packet binds the tracked autonomous.py bytes. Run the real CLI
    # in a fresh interpreter so instrumented imports cannot replace that checkout.
    def run(value: dict) -> dict:
        folder = tmp_path_factory.mktemp("t16")
        source = write_json(folder / "packet.json", value)
        output = folder / "report.json"
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/replay_t16_transfer.py"),
                "--packet",
                str(source),
                "--output",
                str(output),
            ],
            cwd=ROOT,
            env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        return read_json(output)

    return run


def validation_message(error: subprocess.CalledProcessError) -> str:
    assert error.returncode == 1
    final = error.stderr.rsplit("Traceback (most recent call last):", 1)[-1]
    failure = re.search(
        r"(?m)^(?:ValueError|(?:pydantic_core\._pydantic_core\.)?ValidationError): ", final
    )
    assert failure, error.stderr
    return final[failure.end() :]


def packet():
    return read_json(TRACK / "study/fixture-packet.json")


def test_frozen_replay_retains_all_attempts_and_separates_attribution(replay):
    first = replay(packet())
    assert first == replay(packet())
    assert first["evidence_level"] == "E2"
    assert first["empirical_transfer_demonstrated"] is False
    assert first["auto_promotion_allowed"] is False
    assert first["attempt_count"] == 12
    assert first["primary_scenarios"] == 2
    pairs = {row["comparison_id"]: row for row in first["comparisons"]}
    for name in ("frame-recovery", "pelican-recovery"):
        assert pairs[name]["delta"]["goal_success"] == 1
        assert pairs[name]["delta"]["improvement"] == 1
        assert pairs[name]["delta"]["verified_goal_recovery"] == 1
        assert pairs[name]["delta"]["brier_score"] == 0
    clearance = pairs["checkpoint-is-not-recovery"]["arms"]["transfer"]
    assert clearance["error_clearance_count"] == 1
    assert clearance["goal_success"] is False
    assert clearance["verified_goal_recovery"] is False
    exhausted = pairs["budget-exhaustion"]["arms"]["transfer"]
    assert exhausted["goal_state_matches"] is True
    assert exhausted["goal_success"] is False
    assert exhausted["trial"]["status"] == "generation-failed"
    assert exhausted["termination_reason"] == "step-budget-exhausted"
    failed = pairs["terminal-error"]["arms"]["transfer"]
    assert failed["trajectory_metrics"]["final_score"] == 1
    assert failed["goal_success"] is False
    assert failed["trial"]["status"] == "generation-failed"
    assert failed["brier_score"] == pytest.approx(0.75**2)
    assert pairs["no-fault-control"]["delta"]["goal_success"] == 0
    assert pairs["no-fault-control"]["arms"]["transfer"]["verified_goal_recovery"] is False
    # Both primary conditions are equally calibrated in this constructed fixture.
    assert first["primary_mean_delta"]["goal_success"] == 1
    assert first["primary_mean_delta"]["brier_score"] == 0


@pytest.mark.parametrize(
    "change, message",
    [
        ("missing-arm", "baseline and transfer"),
        ("duplicate-arm", "baseline and transfer"),
        ("duplicate-comparison", "comparison identifiers"),
        ("scenario-overlap", "acquisition"),
        ("content-overlap", "acquisition"),
        ("same-scenario-different-input", "scenario input"),
        ("fault-mismatch", "matched faults"),
        ("reference-drift", "reference actions"),
        ("unknown-probability", "probability_success"),
        ("empirical-label", "evidence_kind"),
    ],
)
def test_packet_rejects_unmatched_contaminated_or_relabelled_inputs(replay, change, message):
    value = copy.deepcopy(packet())
    first = value["comparisons"][0]
    if change == "missing-arm":
        first["arms"].pop()
    elif change == "duplicate-arm":
        first["arms"][1]["condition_id"] = "baseline"
    elif change == "duplicate-comparison":
        value["comparisons"][1]["comparison_id"] = first["comparison_id"]
    elif change == "scenario-overlap":
        value["acquisition"][0]["scenario_id"] = first["scenario_id"]
    elif change == "content-overlap":
        value["acquisition"][0]["target_indices"] = first["target_indices"]
    elif change == "same-scenario-different-input":
        value["comparisons"][2]["target_indices"] = value["comparisons"][1]["target_indices"]
    elif change == "fault-mismatch":
        first["arms"][1]["faults"] = []
    elif change == "reference-drift":
        value["reference_source_blob"] = "0" * 40
    elif change == "unknown-probability":
        first["arms"][1]["probability_success"] = float("nan")
    else:
        value["evidence_kind"] = "empirical"
    with pytest.raises(subprocess.CalledProcessError) as error:
        replay(value)
    assert message in validation_message(error.value)


def test_checkpoint_fault_before_normal_goal_is_not_skill_recovery(replay):
    value = packet()
    for arm in value["comparisons"][0]["arms"]:
        arm["action_indices"] = [8, 2, 8]
    result = replay(value)["comparisons"][0]
    for arm in result["arms"].values():
        assert arm["goal_success"] is True
        assert arm["error_clearance_count"] == 1
        assert arm["verified_goal_recovery"] is False


def test_fault_beyond_shorter_arm_fails_with_a_validation_error(replay):
    value = packet()
    case = value["comparisons"][4]
    case["arms"][1]["action_indices"] = [2]
    with pytest.raises(subprocess.CalledProcessError) as error:
        replay(value)
    assert "actual attempt budget" in validation_message(error.value)
