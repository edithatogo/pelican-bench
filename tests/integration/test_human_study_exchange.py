from __future__ import annotations

import hashlib
from copy import deepcopy
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from PIL import Image, PngImagePlugin

from pelicanbench.human_study import CalibrationSession, validate_calibration_response
from pelicanbench.human_study_exchange import (
    prepare_human_calibration_study,
    response_schema,
    validate_human_calibration_returns,
)
from pelicanbench.io import content_hash, read_json

pytestmark = pytest.mark.integration
KEY = "fixture-only-not-an-operational-study-key-2026"


@pytest.fixture
def inputs(tmp_path: Path):
    images = tmp_path / "source"
    images.mkdir()
    candidates = []
    artifacts = []
    for task, animal in (("task-bird", "pelican"), ("task-cat", "cat")):
        for index, model in enumerate(("model-secret-a", "model-secret-b")):
            identifier = f"{task}-{model}"
            path = images / f"{identifier}.png"
            Image.new("RGB", (8, 8), (80 + index * 100, 40, 70)).save(path)
            candidates.append(
                {
                    "artifact_id": identifier,
                    "task_id": task,
                    "scenario_id": task,
                    "model_id": model,
                    "interface_stratum": "svg",
                    "animal_id": animal,
                    "automatic_score": 0.2 + index * 0.6,
                    "judge_disagreement": 0.3,
                    "valid": index == 0,
                }
            )
            artifacts.append(
                {
                    "artifact_id": identifier,
                    "task_id": task,
                    "path": path.name,
                    "sha256": content_hash(path.read_bytes()),
                    "byte_length": path.stat().st_size,
                    "media_type": "image/png",
                    "prompt": f"Depict the private {animal} scene.",
                }
            )
    spec = {
        "schema_version": "1.1.0",
        "seed": 17,
        "target_artifacts": 4,
        "duplicate_fraction": 0.1,
        "stage_order": ["blind-recognition", "prompt-aware-criteria", "pairwise-preference"],
        "panels": [
            {
                "panel_id": "public",
                "ratings_per_artifact": 2,
                "stages": ["blind-recognition", "prompt-aware-criteria", "pairwise-preference"],
                "eligible_animal_ids": [],
                "eligible_interface_strata": [],
            },
            {
                "panel_id": "ornithology",
                "ratings_per_artifact": 1,
                "stages": ["blind-recognition", "prompt-aware-criteria"],
                "eligible_animal_ids": ["pelican"],
                "eligible_interface_strata": [],
            },
            {
                "panel_id": "illustration",
                "ratings_per_artifact": 1,
                "stages": ["prompt-aware-criteria"],
                "eligible_animal_ids": [],
                "eligible_interface_strata": ["svg"],
            },
        ],
    }
    protocol = tmp_path / "protocol.md"
    protocol.write_text("Fixture protocol only. Blind response locks before prompt disclosure.\n")
    governance = tmp_path / "determination.yaml"
    governance.write_text("decision: fixture-only\n")
    return {
        "candidates": candidates,
        "study_spec": spec,
        "artifact_manifest": {"schema_version": "1.0.0", "artifacts": artifacts},
        "artifact_root": images,
        "output_directory": tmp_path / "batch",
        "study_id": "fixture-study",
        "consent_version": "fixture-consent-v1",
        "blinding_key": KEY,
        "protocol_path": protocol,
        "governance_path": governance,
    }


def _responses():
    return {
        "blind-recognition": {
            "animal_open_text": "bird",
            "mobile_object_open_text": "bike",
            "relation_open_text": "riding",
            "recognition_confidence": 80,
        },
        "prompt-aware-criteria": {
            "animal_defects": "none visible",
            "object_defects": "none visible",
            "interaction_defects": "uncertain contact",
            "animal_rating_1_to_5": 4,
            "object_rating_1_to_5": 5,
            "interaction_rating_1_to_5": 3,
            "criterion_confidence": 75,
        },
        "pairwise-preference": {"pairwise_winner": "A"},
    }


def _returns(bundle: Path):
    plan = read_json(bundle / "restricted/study-plan.json")
    rows = []
    sessions = {
        item["assignment_id"]: CalibrationSession(
            item["assignment_id"], item["artifact_id"], tuple(item["stages"])
        )
        for item in plan["assignments"]
    }
    for stage in ("blind-recognition", "prompt-aware-criteria", "pairwise-preference"):
        for item in plan["assignments"]:
            if stage not in item["stages"]:
                continue
            session = sessions[item["assignment_id"]]
            response = _responses()[stage]
            rows.append(
                {
                    "assignment_id": item["assignment_id"],
                    "artifact_id": item["artifact_id"],
                    "panel": item["panel"],
                    "consent_version": plan["consent_version"],
                    "rater_hash": hashlib.sha256(item["rater_slot"].encode()).hexdigest(),
                    "stage": stage,
                    "response": response,
                    "receipt": session.submit(stage, response).as_dict(),
                }
            )
    return rows


def test_real_counts_eligibility_repeats_blinding_and_determinism(inputs, tmp_path):
    result = prepare_human_calibration_study(**inputs)
    assert result["counts"]["assignments"] == 37  # 29 public + 3 avian + 5 illustration.
    assert result["counts"]["stage_responses"] == 49
    assert result["counts"]["repeat_assignments"] == 3
    assert result["counts"]["by_stage"] == {
        "blind-recognition": 12,
        "pairwise-preference": 20,
        "prompt-aware-criteria": 17,
    }
    assert result["counts"]["by_panel"]["ornithology"]["eligible_artifacts"] == 2
    assert not result["collection_authorized"]
    assert not result["empirical_release_claim_permitted"]
    first = inputs["output_directory"]
    plan = read_json(first / "restricted/study-plan.json")
    assert plan["authority_bindings"]["protocol"]["sha256"] == content_hash(
        inputs["protocol_path"].read_bytes()
    )
    assert plan["authority_bindings"]["governance"]["sha256"] == content_hash(
        inputs["governance_path"].read_bytes()
    )
    by_id = {item["assignment_id"]: item for item in plan["assignments"]}
    for item in plan["assignments"]:
        if item["repeat_of"]:
            original = by_id[item["repeat_of"]]
            assert item["rater_slot"] == original["rater_slot"]
            assert item["source_artifact_ids"] == original["source_artifact_ids"]
            assert item["image_ids"] != original["image_ids"]
            left = first / "blinded/media" / f"{item['image_ids'][0]}.png"
            right = first / "blinded/media" / f"{original['image_ids'][0]}.png"
            assert left.read_bytes() == right.read_bytes()
    for path in (first / "blinded").rglob("*"):
        if path.is_file() and path.suffix != ".png":
            text = path.read_text()
            assert all(
                value not in text
                for value in (
                    "model-secret-",
                    "task-bird",
                    "task-cat",
                    "private pelican",
                    "repeat_of",
                    KEY,
                )
            )
    assert (first / "restricted").stat().st_mode & 0o077 == 0
    assert all(path.stat().st_mode & 0o077 == 0 for path in (first / "restricted").iterdir())
    reversed_inputs = {
        **inputs,
        "candidates": list(reversed(inputs["candidates"])),
        "artifact_manifest": {
            "schema_version": "1.0.0",
            "artifacts": list(reversed(inputs["artifact_manifest"]["artifacts"])),
        },
        "output_directory": tmp_path / "reordered",
    }
    assert prepare_human_calibration_study(**reversed_inputs) == result
    assert (first / "manifest.json").read_bytes() == (
        tmp_path / "reordered/manifest.json"
    ).read_bytes()
    with pytest.raises(ValueError, match="already exists"):
        prepare_human_calibration_study(**inputs)


def test_return_integrity_completeness_and_schema(inputs):
    prepared = prepare_human_calibration_study(**inputs)
    rows = _returns(inputs["output_directory"])
    schema = Draft202012Validator(response_schema())
    assert all(schema.is_valid(row) for row in rows)
    verified = validate_human_calibration_returns(
        rows,
        bundle_directory=inputs["output_directory"],
        expected_manifest_hash=prepared["manifest_hash"],
    )
    assert verified["valid"] and verified["complete"]
    assert verified["records_received"] == 49
    assert verified["raters"] == 7
    assert verified["missing_assignments"] == []
    assert not verified["collection_authorized"]
    assert not verified["empirical_release_claim_permitted"]
    partial = validate_human_calibration_returns(
        rows[:1],
        bundle_directory=inputs["output_directory"],
        expected_manifest_hash=prepared["manifest_hash"],
    )
    assert partial["valid"] and not partial["complete"]
    assert partial["missing_assignments"]


@pytest.mark.parametrize(
    "change",
    [
        "hash",
        "size",
        "missing",
        "escape",
        "symlink",
        "metadata",
        "not-png",
        "duplicate",
        "task",
        "model",
        "missing-animal",
        "numeric-string",
        "boolean-valid",
    ],
)
def test_preparation_rejects_unusable_input_bytes_and_identities(inputs, tmp_path, change):
    entry = inputs["artifact_manifest"]["artifacts"][0]
    path = inputs["artifact_root"] / entry["path"]
    if change == "hash":
        entry["sha256"] = "sha256:" + "0" * 64
    elif change == "size":
        entry["byte_length"] += 1
    elif change == "missing":
        path.unlink()
    elif change == "escape":
        entry["path"] = "../protocol.md"
    elif change == "symlink":
        link = inputs["artifact_root"] / "link.png"
        link.symlink_to(path)
        entry["path"] = link.name
    elif change == "metadata":
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("Comment", "model-secret-a")
        Image.new("RGB", (8, 8)).save(path, pnginfo=metadata)
        entry.update(sha256=content_hash(path.read_bytes()), byte_length=path.stat().st_size)
    elif change == "not-png":
        path.write_text("not a raster")
        entry.update(sha256=content_hash(path.read_bytes()), byte_length=path.stat().st_size)
    elif change == "duplicate":
        inputs["candidates"][1] = inputs["candidates"][0]
    elif change == "task":
        entry["task_id"] = "another-task"
    elif change == "model":
        inputs["candidates"][0]["model_id"] = ""
    elif change == "missing-animal":
        inputs["candidates"][0].pop("animal_id")
    elif change == "numeric-string":
        inputs["candidates"][0]["automatic_score"] = "0.2"
    else:
        inputs["candidates"][0]["valid"] = "false"
    with pytest.raises(ValueError):
        prepare_human_calibration_study(**inputs)
    assert not inputs["output_directory"].exists()


@pytest.mark.parametrize(
    "change",
    [
        "unknown",
        "artifact",
        "panel",
        "consent",
        "stage",
        "extra",
        "rater",
        "receipt",
        "response",
        "duplicate",
        "order",
        "empty",
    ],
)
def test_returns_reject_relational_and_chain_failures(inputs, change):
    prepared = prepare_human_calibration_study(**inputs)
    rows = _returns(inputs["output_directory"])
    if change == "unknown":
        rows[0]["assignment_id"] = "unknown"
    elif change in {"artifact", "panel", "consent", "stage"}:
        field = {
            "artifact": "artifact_id",
            "panel": "panel",
            "consent": "consent_version",
            "stage": "stage",
        }[change]
        rows[0][field] = "unassigned"
    elif change == "extra":
        rows[0]["contact"] = {"email": "fixture@example.invalid"}
    elif change == "rater":
        rows[0]["rater_hash"] = "not-a-pseudonym"
    elif change == "receipt":
        rows[0]["receipt"]["response_hash"] = "sha256:" + "0" * 64
    elif change == "response":
        rows[0]["response"] = {**rows[0]["response"], "notes": {"contact": "fixture"}}
    elif change == "duplicate":
        rows.insert(1, deepcopy(rows[0]))
    elif change == "order":
        pair = next(row for row in rows if row["stage"] == "pairwise-preference")
        rows.remove(pair)
        rows.insert(0, pair)
    else:
        rows = []
    with pytest.raises(ValueError):
        validate_human_calibration_returns(
            rows,
            bundle_directory=inputs["output_directory"],
            expected_manifest_hash=prepared["manifest_hash"],
        )


def test_repeats_and_ratings_cannot_switch_or_duplicate_rater_ownership(inputs):
    prepared = prepare_human_calibration_study(**inputs)
    rows = _returns(inputs["output_directory"])
    plan = read_json(inputs["output_directory"] / "restricted/study-plan.json")
    repeat = next(item for item in plan["assignments"] if item["repeat_of"])
    for row in rows:
        if row["assignment_id"] == repeat["assignment_id"]:
            row["rater_hash"] = "f" * 64
    with pytest.raises(ValueError, match="ownership"):
        validate_human_calibration_returns(
            rows,
            bundle_directory=inputs["output_directory"],
            expected_manifest_hash=prepared["manifest_hash"],
        )
    rows = _returns(inputs["output_directory"])
    for row in rows:
        row["rater_hash"] = "a" * 64
    with pytest.raises(ValueError, match="multiple panel slots"):
        validate_human_calibration_returns(
            rows,
            bundle_directory=inputs["output_directory"],
            expected_manifest_hash=prepared["manifest_hash"],
        )


@pytest.mark.parametrize("change", ["plan", "image", "extra", "manifest"])
def test_retained_manifest_and_every_exported_file_are_verified(inputs, change):
    prepared = prepare_human_calibration_study(**inputs)
    root = inputs["output_directory"]
    if change == "plan":
        path = root / "restricted/study-plan.json"
        path.write_text(path.read_text().replace('"fixture-consent-v1"', '"changed-consent"'))
    elif change == "image":
        next((root / "blinded/media").glob("*.png")).write_bytes(b"changed")
    elif change == "extra":
        (root / "unexpected.txt").write_text("unexpected")
    else:
        (root / "manifest.json").write_text("{}")
    with pytest.raises(ValueError):
        validate_human_calibration_returns(
            [{}], bundle_directory=root, expected_manifest_hash=prepared["manifest_hash"]
        )


@pytest.mark.parametrize("value", [True, "4", float("nan"), float("inf"), {}, [], 10**1_000])
def test_strict_stage_numbers_reject_boolean_string_and_nonfinite_values(value):
    response = {**_responses()["prompt-aware-criteria"], "animal_rating_1_to_5": value}
    assert not validate_calibration_response("prompt-aware-criteria", response).valid
    blind = {**_responses()["blind-recognition"], "recognition_confidence": value}
    assert not validate_calibration_response("blind-recognition", blind).valid


@pytest.mark.parametrize(
    "value", [{"email": "fixture@example.invalid"}, ["bird"], True, 3, " ", "x" * 2_001]
)
def test_stage_text_is_bounded_plain_text(value):
    response = {**_responses()["blind-recognition"], "animal_open_text": value}
    assert not validate_calibration_response("blind-recognition", response).valid


def test_response_field_allowlist_closes_nested_contact_and_casing_loopholes():
    for field in ("contact", "notes", "Animal_open_text", "EMAIL"):
        response = {
            **_responses()["blind-recognition"],
            field: {"email": "fixture@example.invalid"},
        }
        assert not validate_calibration_response("blind-recognition", response).valid


def test_underfilled_plan_reports_actual_workload_and_explicit_gap(inputs):
    inputs["study_spec"]["target_artifacts"] = 96
    result = prepare_human_calibration_study(**inputs)
    assert result["counts"]["selected_artifacts"] == 4
    assert "candidate-count-below-study-target" in result["blockers"]
    assert not result["collection_authorized"]


def test_declared_panel_eligibility_does_not_infer_controls_from_free_text(inputs):
    inputs["study_spec"]["panels"][1]["sampling"] = (
        "avian tasks and high-disagreement non-avian controls"
    )
    result = prepare_human_calibration_study(**inputs)
    assert result["counts"]["by_panel"]["ornithology"]["eligible_artifacts"] == 2


def test_repeat_blind_responses_lock_before_any_criteria(inputs):
    prepared = prepare_human_calibration_study(**inputs)
    rows = [
        row for row in _returns(inputs["output_directory"]) if row["stage"] == "blind-recognition"
    ]
    plan = read_json(inputs["output_directory"] / "restricted/study-plan.json")
    repeats = {
        item["assignment_id"]
        for item in plan["assignments"]
        if item["repeat_of"] and "blind-recognition" in item["stages"]
    }
    assert repeats <= {row["assignment_id"] for row in rows}
    result = validate_human_calibration_returns(
        rows,
        bundle_directory=inputs["output_directory"],
        expected_manifest_hash=prepared["manifest_hash"],
    )
    assert result["valid"] and not result["complete"]
    assert result["by_stage"] == {"blind-recognition": 12}


@pytest.mark.parametrize("missing", ["repeat", "other-model"])
def test_no_prompt_disclosure_until_all_same_task_blind_records_are_locked(inputs, missing):
    prepared = prepare_human_calibration_study(**inputs)
    plan = read_json(inputs["output_directory"] / "restricted/study-plan.json")
    repeat = next(
        item for item in plan["assignments"] if item["panel"] == "ornithology" and item["repeat_of"]
    )
    if missing == "repeat":
        omitted = repeat["assignment_id"]
    else:
        omitted = next(
            item["assignment_id"]
            for item in plan["assignments"]
            if item["rater_slot"] == repeat["rater_slot"]
            and not item["repeat_of"]
            and item["assignment_id"] != repeat["repeat_of"]
        )
    rows = [
        row
        for row in _returns(inputs["output_directory"])
        if not (row["assignment_id"] == omitted and row["stage"] == "blind-recognition")
    ]
    with pytest.raises(ValueError, match="all same-task"):
        validate_human_calibration_returns(
            rows,
            bundle_directory=inputs["output_directory"],
            expected_manifest_hash=prepared["manifest_hash"],
        )


def test_rater_allocation_may_reuse_a_person_across_tasks(inputs):
    prepared = prepare_human_calibration_study(**inputs)
    plan = read_json(inputs["output_directory"] / "restricted/study-plan.json")
    task_slots = {}
    for item in plan["assignments"]:
        if item["panel"] == "public":
            task_slots.setdefault(item["source_task_id"], item["rater_slot"])
    assert len(task_slots) == 2
    assert len(set(task_slots.values())) == 2
    selected = {
        item["assignment_id"]
        for item in plan["assignments"]
        if item["rater_slot"] in task_slots.values()
    }
    rows = _returns(inputs["output_directory"])
    for row in rows:
        if row["assignment_id"] in selected:
            row["rater_hash"] = "e" * 64
    result = validate_human_calibration_returns(
        rows,
        bundle_directory=inputs["output_directory"],
        expected_manifest_hash=prepared["manifest_hash"],
    )
    assert result["valid"] and result["complete"]
    assert result["raters"] == 6


def test_changed_source_bytes_cannot_replay_old_batch_responses(inputs, tmp_path):
    prepare_human_calibration_study(**inputs)
    old_rows = _returns(inputs["output_directory"])
    entry = inputs["artifact_manifest"]["artifacts"][0]
    path = inputs["artifact_root"] / entry["path"]
    Image.new("RGB", (8, 8), (255, 255, 0)).save(path)
    entry.update(sha256=content_hash(path.read_bytes()), byte_length=path.stat().st_size)
    inputs["output_directory"] = tmp_path / "changed-input-batch"
    changed = prepare_human_calibration_study(**inputs)
    with pytest.raises(ValueError, match="unknown assignment"):
        validate_human_calibration_returns(
            old_rows,
            bundle_directory=inputs["output_directory"],
            expected_manifest_hash=changed["manifest_hash"],
        )


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        (
            "stages",
            ["prompt-aware-criteria", "blind-recognition"],
            "stages must follow the declared stage order",
        ),
        (
            "stages",
            ["pairwise-preference"],
            "pairwise panels must include the preceding blind and criterion stages",
        ),
        ("eligible_animal_ids", "pelican", "eligible_animal_ids must be a bounded string array"),
        ("ratings_per_artifact", True, "ratings_per_artifact must be an integer"),
    ],
)
def test_panel_contract_cannot_bypass_staging_or_infer_eligibility(inputs, field, value, message):
    inputs["study_spec"]["panels"][0][field] = value
    with pytest.raises(ValueError, match=message):
        prepare_human_calibration_study(**inputs)
    assert not inputs["output_directory"].exists()


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("not-object", "artifact manifest must be an object"),
        ("contact-field", "artifact manifest has missing or unexpected fields"),
        ("entry-contact-field", "artifact manifest entry has missing or unexpected fields"),
        ("missing-candidate", "manifest must cover exactly the candidate set"),
        ("duplicate-artifact", "manifest has an unknown or duplicate artifact"),
        ("different-prompt", "one task must retain the same prompt and animal identity"),
    ],
)
def test_manifest_rejects_hidden_contact_data_and_ambiguous_task_coverage(inputs, change, message):
    manifest = inputs["artifact_manifest"]
    if change == "not-object":
        inputs["artifact_manifest"] = []
    elif change == "contact-field":
        manifest["contact"] = {"email": "fixture@example.invalid"}
    elif change == "entry-contact-field":
        manifest["artifacts"][0]["notes"] = {"email": "fixture@example.invalid"}
    elif change == "missing-candidate":
        manifest["artifacts"].pop()
    elif change == "duplicate-artifact":
        manifest["artifacts"][1] = deepcopy(manifest["artifacts"][0])
    else:
        manifest["artifacts"][1]["prompt"] = "A different task under the same task ID."
    with pytest.raises(ValueError, match=message):
        prepare_human_calibration_study(**inputs)
    assert not inputs["output_directory"].exists()


@pytest.mark.parametrize("authority", ["protocol", "governance"])
def test_empty_authority_file_cannot_be_bound_as_review_evidence(inputs, authority):
    inputs[f"{authority}_path"].write_bytes(b"")
    with pytest.raises(ValueError, match=f"{authority} must be an existing nonempty"):
        prepare_human_calibration_study(**inputs)
    assert not inputs["output_directory"].exists()


def test_weak_blinding_key_cannot_produce_a_distributable_batch(inputs):
    inputs["blinding_key"] = "short-fixture-key"
    with pytest.raises(ValueError, match="blinding_key must contain at least 32 bytes"):
        prepare_human_calibration_study(**inputs)
    assert not inputs["output_directory"].exists()


@pytest.mark.parametrize("out_of_order", ["repeat-before-original", "pair-before-criteria"])
def test_linked_assignment_prerequisites_survive_valid_individual_receipts(inputs, out_of_order):
    prepared = prepare_human_calibration_study(**inputs)
    rows = _returns(inputs["output_directory"])
    if out_of_order == "repeat-before-original":
        plan = read_json(inputs["output_directory"] / "restricted/study-plan.json")
        repeat = next(
            item
            for item in plan["assignments"]
            if item["repeat_of"] and "blind-recognition" in item["stages"]
        )
        moved = next(
            row
            for row in rows
            if row["assignment_id"] == repeat["assignment_id"]
            and row["stage"] == "blind-recognition"
        )
        position = 0
    else:
        moved = next(row for row in rows if row["stage"] == "pairwise-preference")
        position = next(
            index for index, row in enumerate(rows) if row["stage"] != "blind-recognition"
        )
    rows.remove(moved)
    rows.insert(position, moved)
    # Each receipt remains valid for its own assignment. Cross-assignment order is essential.
    with pytest.raises(ValueError, match="assignment prerequisites have not been completed"):
        validate_human_calibration_returns(
            rows,
            bundle_directory=inputs["output_directory"],
            expected_manifest_hash=prepared["manifest_hash"],
        )


def test_empty_specialist_panel_reports_a_gap_without_substituting_other_animals(inputs):
    inputs["study_spec"]["panels"][1]["eligible_animal_ids"] = ["penguin"]
    result = prepare_human_calibration_study(**inputs)
    assert result["counts"]["by_panel"]["ornithology"]["eligible_artifacts"] == 0
    assert "declared-panel-has-no-eligible-artifacts" in result["blockers"]
    assert not result["collection_authorized"]
    plan = read_json(inputs["output_directory"] / "restricted/study-plan.json")
    assert all(item["panel"] != "ornithology" for item in plan["assignments"])
