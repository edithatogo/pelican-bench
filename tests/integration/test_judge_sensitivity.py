from __future__ import annotations

from copy import deepcopy

import pytest

from pelicanbench.judge_calibration import analyse_judge_sensitivity


def _inputs():
    panel = {
        "judges": [
            {"judge_id": "fixture/a1", "family": "a", "roles": ["quality"]},
            {"judge_id": "fixture/a2", "family": "a", "roles": ["quality"]},
            {"judge_id": "fixture/b", "family": "b", "roles": ["quality"]},
            {"judge_id": "fixture/c", "family": "c", "roles": ["quality"]},
        ]
    }
    manifest = {
        "canaries": [
            {
                "canary_id": name,
                "artifact_id": name,
                "task_id": "task-1",
                "applicable_roles": ["quality"],
            }
            for name in ("better", "worse")
        ],
        "prespecified_ordering_checks": [
            {
                "check_id": "better-over-worse",
                "better_canary_id": "better",
                "worse_canary_id": "worse",
            }
        ],
    }
    scores = {"better": (0.9, 0.9, 0.6, 0.3), "worse": (0.8, 0.8, 0.5, 0.2)}
    rows = [
        {
            "judge_id": judge["judge_id"],
            "judge_revision": "fixture-revision-1",
            "role": "quality",
            "dimension": "overall-quality",
            "task_id": f"task-{task}",
            "artifact_id": artifact,
            "generator_family": "a",
            "score": scores[artifact][index],
        }
        for task in (1, 2, 3)
        for artifact in ("better", "worse")
        for index, judge in enumerate(panel["judges"])
    ]
    return rows, panel, manifest


def _report(rows, panel, manifest):
    return analyse_judge_sensitivity(rows, panel, manifest, bootstrap_samples=100, seed=17)


def test_family_balancing_ordering_and_paired_task_uncertainty_are_diagnostic():
    rows, panel, manifest = _inputs()
    report = _report(rows, panel, manifest)
    assert report == _report(reversed(rows), panel, manifest)
    assert report["evidence_level"] == "E2"
    assert not report["empirical_release_claim_permitted"]
    assert not report["production_eligible"]
    stratum = report["strata"][0]
    assert stratum["matched_artifacts"] == 6
    assert stratum["scores"][0]["panel_mean"] == pytest.approx(0.6)
    assert stratum["ordering_passed"]
    assert all(item["status"] == "passed" for item in stratum["ordering_checks"])
    same_family = stratum["generator_family_contrasts"][0]
    assert same_family["family"] == "a"
    assert same_family["matched_artifacts"] == 6
    assert same_family["task_clusters"] == 3
    assert same_family["mean_difference"] == pytest.approx(0.45)
    assert same_family["interval"] == pytest.approx([0.45, 0.45])
    assert all(item["rankings_unchanged"] for item in stratum["leave_one_family_out"])


def test_family_omission_detects_reversal_and_ties_within_tasks_only():
    rows, panel, manifest = _inputs()
    for row in rows:
        if row["judge_id"] == "fixture/c":
            row["score"] = 0.0 if row["artifact_id"] == "better" else 0.6
    stratum = _report(rows, panel, manifest)["strata"][0]
    assert not stratum["ordering_passed"]
    check = stratum["ordering_checks"][0]
    assert check["status"] == "failed"
    assert (
        next(item for item in check["judge_checks"] if item["judge_id"] == "fixture/c")["margin"]
        < 0
    )
    omitted = next(
        item for item in stratum["leave_one_family_out"] if item["omitted_family"] == "c"
    )
    assert omitted["within_task_pairs"] == 3
    assert omitted["strict_rank_reversals"] == 3
    assert not omitted["rankings_unchanged"]

    for row in rows:
        row["score"] = 0.5
    tied = _report(rows, panel, manifest)["strata"][0]
    assert not tied["ordering_passed"]  # A tie never passes a strict better-than check.
    assert tied["ordering_checks"][0]["panel_margin"] == 0
    assert all(item["strict_rank_reversals"] == 0 for item in tied["leave_one_family_out"])


def test_partial_panels_and_absent_generator_metadata_remain_explicitly_unavailable():
    rows, panel, manifest = _inputs()
    rows = [row for row in rows if row["task_id"] == "task-1"]
    for row in rows:
        row.pop("generator_family")
    rows.pop(0)
    panel["judges"].append(
        {"judge_id": "fixture/blind", "family": "b", "roles": ["blind-open-set"]}
    )
    report = _report(rows, panel, manifest)
    assert report["unobserved_roles"] == ["blind-open-set"]
    stratum = report["strata"][0]
    assert stratum["matched_artifacts"] == 1
    assert stratum["unmatched_artifacts"][0]["missing_judge_ids"] == ["fixture/a1"]
    assert stratum["ordering_checks"][0]["status"] == "unavailable"
    assert not stratum["ordering_passed"]
    assert stratum["generator_family_contrasts"] == []
    assert stratum["generator_family_unavailable_artifacts"] == 1
    assert stratum["family_contrasts"][0]["interval"] is None
    assert stratum["family_contrasts"][0]["interval_status"] == "insufficient-task-clusters"
    assert all(item["rankings_unchanged"] is None for item in stratum["leave_one_family_out"])


def test_one_family_cannot_supply_family_sensitivity():
    rows, panel, manifest = _inputs()
    panel["judges"] = panel["judges"][:2]
    rows = [row for row in rows if row["judge_id"] in {"fixture/a1", "fixture/a2"}]
    stratum = _report(rows, panel, manifest)["strata"][0]
    assert stratum["family_sensitivity_status"] == "insufficient-families"
    assert stratum["family_contrasts"] == []
    assert stratum["leave_one_family_out"] == []


def test_paired_contrasts_weight_tasks_equally_even_with_unequal_artifact_counts():
    rows, panel, manifest = _inputs()
    panel["judges"] = [panel["judges"][0], panel["judges"][2]]
    unequal = [
        {
            **rows[0],
            "judge_id": judge,
            "task_id": task,
            "artifact_id": f"artifact-{index}",
            "score": score if judge == "fixture/a1" else 1 - score,
        }
        for task, count, score in (("many-artifacts", 10, 0.9), ("one-artifact", 1, 0.1))
        for index in range(count)
        for judge in ("fixture/a1", "fixture/b")
    ]
    contrast = _report(unequal, panel, manifest)["strata"][0]["generator_family_contrasts"][0]
    assert contrast["matched_artifacts"] == 11
    assert contrast["task_clusters"] == 2
    assert contrast["mean_difference"] == pytest.approx(0)
    assert contrast["interval"] == pytest.approx([-0.8, 0.8])


def test_omission_records_new_ties_without_collapsing_dimensions():
    rows, panel, manifest = _inputs()
    for row in rows:
        if row["judge_id"] == "fixture/b":
            row["score"] = 0.5 if row["artifact_id"] == "better" else 0.6
    reversed_dimension = [{**row, "dimension": "other", "score": 1 - row["score"]} for row in rows]
    strata = _report([*rows, *reversed_dimension], panel, manifest)["strata"]
    assert len(strata) == 2
    for stratum in strata:
        omitted = next(
            item for item in stratum["leave_one_family_out"] if item["omitted_family"] == "c"
        )
        assert omitted["tie_changes"] == 3
        assert omitted["strict_rank_reversals"] == 0
        assert not omitted["rankings_unchanged"]


def test_absent_complete_panels_or_prespecified_checks_never_pass():
    rows, panel, manifest = _inputs()
    unavailable = _report(rows[:1], panel, manifest)["strata"][0]
    assert unavailable["family_sensitivity_status"] == "unavailable"
    assert unavailable["scores"] == []
    assert unavailable["family_contrasts"][0]["mean_difference"] is None
    assert unavailable["leave_one_family_out"][0]["max_absolute_shift"] is None
    manifest["prespecified_ordering_checks"] = []
    no_checks = _report(rows, panel, manifest)["strata"][0]
    assert no_checks["ordering_status"] == "unavailable"
    assert not no_checks["ordering_passed"]


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("score", float("nan"), "probability"),
        ("score", float("inf"), "probability"),
        ("score", True, "probability"),
        ("score", -0.1, "probability"),
        ("score", None, "probability"),
        ("judge_id", "unlisted", "declared judge"),
        ("role", "unlisted", "declared role"),
        ("judge_revision", "", "judge_revision"),
        ("judge_revision", "other-revision", "one revision"),
        ("task_id", "", "task_id"),
        ("dimension", "", "dimension"),
        ("generator_family", "b", "generator family"),
    ],
)
def test_sensitivity_rejects_unusable_or_inconsistent_observations(field, value, message):
    rows, panel, manifest = _inputs()
    rows[0][field] = value
    with pytest.raises(ValueError, match=message):
        _report(rows, panel, manifest)


def test_duplicate_rows_and_unbounded_work_fail_closed():
    rows, panel, manifest = _inputs()
    with pytest.raises(ValueError, match="unique"):
        _report([*rows, rows[0]], panel, manifest)
    with pytest.raises(ValueError, match="cannot be empty"):
        _report([], panel, manifest)
    with pytest.raises(ValueError, match="bootstrap_samples"):
        analyse_judge_sensitivity(rows, panel, manifest, bootstrap_samples=20_001)
    with pytest.raises(ValueError, match="seed"):
        analyse_judge_sensitivity(rows, panel, manifest, seed=True)
    with pytest.raises(ValueError, match="observation/bootstrap"):
        analyse_judge_sensitivity([rows[0]] * 1_001, panel, manifest, bootstrap_samples=20_000)
    with pytest.raises(ValueError, match="observation/bootstrap"):
        _report([rows[0]] * 20_001, panel, manifest)


def test_rank_and_ordering_comparison_budgets_are_bounded_before_resampling():
    rows, panel, manifest = _inputs()
    panel["judges"] = [panel["judges"][0], panel["judges"][2]]
    many_artifacts = [
        {**rows[0], "judge_id": judge["judge_id"], "artifact_id": f"artifact-{index}"}
        for judge in panel["judges"]
        for index in range(1_001)
    ]
    with pytest.raises(ValueError, match="pair comparison limit"):
        _report(many_artifacts, panel, manifest)
    manifest["prespecified_ordering_checks"] = [
        {**manifest["prespecified_ordering_checks"][0], "check_id": f"check-{index}"}
        for index in range(1_000)
    ]
    many_dimensions = [{**rows[0], "dimension": f"dimension-{index}"} for index in range(501)]
    with pytest.raises(ValueError, match="ordering comparison limit"):
        _report(many_dimensions, panel, manifest)


def test_ordering_manifest_and_panel_must_be_unambiguous():
    rows, panel, manifest = _inputs()
    duplicate_panel = deepcopy(panel)
    duplicate_panel["judges"].append(panel["judges"][0])
    with pytest.raises(ValueError, match="unique"):
        _report(rows, duplicate_panel, manifest)
    manifest["prespecified_ordering_checks"][0]["worse_canary_id"] = "missing"
    with pytest.raises(ValueError, match="canary"):
        _report(rows, panel, manifest)


@pytest.mark.parametrize("invalid", [None, "judges", [None]])
def test_panel_structure_is_validated_at_the_boundary(invalid):
    rows, panel, manifest = _inputs()
    panel["judges"] = invalid
    with pytest.raises(ValueError, match="judges"):
        _report(rows, panel, manifest)


def test_invalid_roles_canaries_and_nonobject_scores_fail_closed():
    rows, panel, manifest = _inputs()
    for roles in ([], "quality", ["quality", "quality"]):
        panel["judges"][0]["roles"] = roles
        with pytest.raises(ValueError, match="roles"):
            _report(rows, panel, manifest)
    rows, panel, manifest = _inputs()
    manifest["canaries"].append(manifest["canaries"][0])
    with pytest.raises(ValueError, match="canary identifiers must be unique"):
        _report(rows, panel, manifest)
    rows, panel, manifest = _inputs()
    manifest["canaries"][1]["task_id"] = "different-task"
    with pytest.raises(ValueError, match="within the same task"):
        _report(rows, panel, manifest)
    with pytest.raises(ValueError, match="score observation must be an object"):
        _report([None], panel, manifest)
