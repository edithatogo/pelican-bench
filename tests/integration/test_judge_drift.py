"""Matched drift diagnostics do not admit empirical calibration evidence."""

from __future__ import annotations

from copy import deepcopy

import pytest

from pelicanbench.judge_drift import analyse_judge_drift

PROTOCOL = "sha256:" + "1" * 64
RENDER = "sha256:" + "2" * 64
QUESTIONS = "sha256:" + "3" * 64


def _inputs():
    panel = {
        "judges": [
            {"judge_id": "fixture/a1", "family": "a", "roles": ["atomic"]},
            {"judge_id": "fixture/a2", "family": "a", "roles": ["atomic"]},
            {"judge_id": "fixture/b", "family": "b", "roles": ["atomic"]},
        ]
    }
    baseline = [
        {
            "judge_id": judge["judge_id"],
            "judge_revision": "before",
            "role": "atomic",
            "dimension": "recognition",
            "task_id": f"task-{task}",
            "artifact_id": f"artifact-{task}",
            "render_hash": RENDER,
            "question_set_hash": QUESTIONS,
            "score": 0.4,
        }
        for task in range(3)
        for judge in panel["judges"]
    ]
    current = [
        {
            **row,
            "judge_revision": "after",
            "score": 0.6 if row["judge_id"] != "fixture/b" else 0.4,
        }
        for row in baseline
    ]
    return baseline, current, panel


def _report(baseline, current, panel, **kwargs):
    return analyse_judge_drift(
        baseline,
        current,
        panel,
        {"canaries": [], "prespecified_ordering_checks": []},
        baseline_protocol_hash=PROTOCOL,
        current_protocol_hash=PROTOCOL,
        bootstrap_samples=100,
        seed=17,
        **kwargs,
    )


def test_matched_drift_preserves_family_weights_and_revision_provenance():
    baseline, current, panel = _inputs()
    report = _report(baseline, current, panel)
    assert report == _report(reversed(baseline), reversed(current), panel)
    assert report["evidence_level"] == "E2"
    assert report["empirical_release_claim_permitted"] is False
    assert report["production_eligible"] is False
    assert all(item["changed"] for item in report["judge_revisions"])
    stratum = report["strata"][0]
    assert stratum["matched_complete_artifacts"] == 3
    assert stratum["panel"]["mean_difference"] == pytest.approx(0.1)
    assert stratum["panel"]["interval"] == pytest.approx([0.1, 0.1])
    assert stratum["panel"]["status"] == "diagnostic-shift"
    assert stratum["judges"][2]["status"] == "within-tolerance"


def test_missing_observations_cannot_change_the_panel_composition():
    baseline, current, panel = _inputs()
    current = [row for row in current if row["judge_id"] != "fixture/b"]
    report = _report(baseline, current, panel)
    stratum = report["strata"][0]
    assert stratum["matched_complete_artifacts"] == 0
    assert stratum["panel"]["mean_difference"] is None
    assert stratum["panel"]["status"] == "unavailable"
    assert all(item["status"] == "unavailable" for item in stratum["families"])
    assert stratum["judges"][0]["status"] == "diagnostic-shift"
    assert stratum["judges"][2]["unmatched_baseline_observations"] == 3
    assert stratum["judges"][2]["status"] == "unavailable"


def test_one_task_and_missing_periods_never_supply_a_no_drift_result():
    baseline, current, panel = _inputs()
    single = _report(baseline[:3], current[:3], panel)["strata"][0]
    assert single["panel"]["mean_difference"] == pytest.approx(0.1)
    assert single["panel"]["interval"] is None
    assert single["panel"]["status"] == "unavailable"
    missing = _report(baseline, [], panel)["strata"][0]
    assert missing["panel"]["status"] == "unavailable"
    assert missing["panel"]["mean_difference"] is None
    with pytest.raises(ValueError, match="at least one"):
        _report([], [], panel)


def test_uncertainty_and_task_weighting_are_retained():
    baseline, current, panel = _inputs()
    for row in current:
        row["score"] = 0.8 if row["task_id"] == "task-0" else 0.2
    contrast = _report(baseline, current, panel)["strata"][0]["panel"]
    assert contrast["mean_difference"] == pytest.approx(0)
    assert contrast["status"] == "uncertain"
    assert contrast["interval"][0] < -0.05 < 0.05 < contrast["interval"][1]


@pytest.mark.parametrize("field", ["render_hash", "question_set_hash"])
def test_changed_or_missing_hash_bindings_are_rejected(field):
    baseline, current, panel = _inputs()
    invalid = deepcopy(current)
    invalid[0][field] = "sha256:" + "9" * 64
    with pytest.raises(ValueError, match="binding"):
        _report(baseline, invalid, panel)
    for bad in (None, "", "unbound", "sha256:" + "Z" * 64):
        invalid = deepcopy(current)
        invalid[0][field] = bad
        with pytest.raises(ValueError, match="SHA-256"):
            _report(baseline, invalid, panel)


def test_protocol_mismatch_and_malformed_work_limits_fail_closed():
    baseline, current, panel = _inputs()
    for after in ("sha256:" + "4" * 64, "protocol"):
        with pytest.raises(ValueError, match=r"protocol|SHA-256"):
            analyse_judge_drift(
                baseline,
                current,
                panel,
                {"canaries": [], "prespecified_ordering_checks": []},
                baseline_protocol_hash=PROTOCOL,
                current_protocol_hash=after,
            )
    for threshold in (-0.1, True, float("nan")):
        with pytest.raises(ValueError, match="maximum_absolute_shift"):
            _report(baseline, current, panel, maximum_absolute_shift=threshold)
    with pytest.raises(ValueError, match="work limit"):
        _report(baseline * 3_000, current, panel)
    current[0]["judge_revision"] = "mixed-revision"
    with pytest.raises(ValueError, match="one revision"):
        _report(baseline, current, panel)
