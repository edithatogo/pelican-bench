from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image

from pelicanbench.human_collection_v2 import ConsentDocument, HumanCollectionV2
from pelicanbench.human_study import CalibrationSession
from pelicanbench.human_study_exchange import prepare_human_calibration_study
from pelicanbench.io import canonical_json, content_hash, read_json

pytestmark = pytest.mark.integration
OPERATOR = "synthetic-operator-capability-not-for-production-2026"
SERVER_KEY = b"synthetic-server-key-only-2026-12-15-0001"
PSEUDONYM_KEY = b"synthetic-pseudonym-key-only-2026-12-15-0002"
PERSON_A = "74bf0e08-12e9-4c01-967f-c4d131a5eae1"
PERSON_B = "6b39f81b-e7ec-4e39-ae72-65e49806010c"
RESPONSES = {
    "blind-recognition": {
        "animal_open_text": "synthetic bird",
        "mobile_object_open_text": "bicycle",
        "relation_open_text": "riding",
        "recognition_confidence": 80,
    },
    "prompt-aware-criteria": {
        "animal_defects": "none",
        "object_defects": "none",
        "interaction_defects": "none",
        "animal_rating_1_to_5": 4,
        "object_rating_1_to_5": 4,
        "interaction_rating_1_to_5": 4,
        "criterion_confidence": 80,
    },
    "pairwise-preference": {"pairwise_winner": "tie"},
}


@pytest.fixture
def prepared(tmp_path: Path, request):
    source = tmp_path / "images"
    source.mkdir()
    candidates, media = [], []
    for index in range(2):
        path = source / f"fixture-{index}.png"
        Image.new("RGB", (8, 8), (40 + index * 80, 50, 60)).save(path)
        candidates.append(
            {
                "artifact_id": path.stem,
                "task_id": "restricted-task",
                "scenario_id": "restricted-task",
                "model_id": f"restricted-model-{index}",
                "interface_stratum": "svg",
                "animal_id": "pelican",
                "automatic_score": 0.2 + index * 0.5,
                "judge_disagreement": 0.3,
                "valid": True,
            }
        )
        media.append(
            {
                "artifact_id": path.stem,
                "task_id": "restricted-task",
                "path": path.name,
                "sha256": content_hash(path.read_bytes()),
                "byte_length": path.stat().st_size,
                "media_type": "image/png",
                "prompt": "Private synthetic pelican prompt.",
            }
        )
    protocol = tmp_path / "synthetic-protocol.md"
    protocol.write_text("Synthetic local exercise, no study authority.\n")
    governance = tmp_path / "synthetic-governance.json"
    governance.write_text('{"scope":"synthetic-only"}\n')
    spec = {
        "schema_version": "1.1.0",
        "seed": 17,
        "target_artifacts": 2,
        "duplicate_fraction": 0.5,
        "stage_order": list(RESPONSES),
        "panels": [
            {
                "panel_id": "public",
                "ratings_per_artifact": 2,
                "stages": list(RESPONSES),
                "eligible_animal_ids": [],
                "eligible_interface_strata": [],
            }
        ],
    }
    if getattr(request, "param", None) == "two-panels":
        spec["panels"].append({**spec["panels"][0], "panel_id": "expert"})
    bundle = tmp_path / "prepared"
    result = prepare_human_calibration_study(
        candidates,
        spec,
        {"schema_version": "1.0.0", "artifacts": media},
        artifact_root=source,
        output_directory=bundle,
        study_id="synthetic-service-exercise",
        consent_version="synthetic-consent-v2",
        blinding_key=b"synthetic-blinding-key-not-for-production",
        protocol_path=protocol,
        governance_path=governance,
    )
    return bundle, result["manifest_hash"]


@pytest.fixture
def system(tmp_path: Path, prepared):
    bundle, manifest_hash = prepared
    clock = [1_800_000_000.0]
    policy = ConsentDocument(
        version="synthetic-consent-v2",
        text="Synthetic local consent exercise. No participants or production authority.",
        session_seconds=60,
        idle_seconds=10,
        invitation_seconds=20,
        withdrawal_seconds=100,
    )
    options = {
        "directory": tmp_path / "private-store",
        "bundle_directory": bundle,
        "expected_manifest_hash": manifest_hash,
        "consent": policy,
        "server_key": SERVER_KEY,
        "pseudonym_key": PSEUDONYM_KEY,
        "operator_token": OPERATOR,
        "clock": lambda: clock[0],
    }
    service = HumanCollectionV2.create(**options)
    plan = read_json(bundle / "restricted/study-plan.json")
    slots = sorted({item["rater_slot"] for item in plan["assignments"]})
    return service, options, clock, plan, slots


def accept(service, slot, person=PERSON_A):
    invitation = service.invite(OPERATOR, participant_reference=person, rater_slots=[slot])
    document = service.consent_document(invitation)
    return service.accept_consent(
        invitation,
        version=document["version"],
        document_hash=document["sha256"],
        accepted=True,
    )


def finish(service, token, plan, slot):
    assignments = [item for item in plan["assignments"] if item["rater_slot"] == slot]
    for stage, response in RESPONSES.items():
        for item in assignments:
            if stage in item["stages"]:
                service.submit(token, item["assignment_id"], stage, response)


def test_consent_binds_exact_document_and_issues_one_time_scoped_capabilities(system):
    service, _, _, plan, slots = system
    invitation = service.invite(OPERATOR, participant_reference=PERSON_A, rater_slots=[slots[0]])
    document = service.consent_document(invitation)
    identifier = plan["assignments"][0]["assignment_id"]
    with pytest.raises(PermissionError):
        service.view(invitation, identifier)
    for changes in (
        {"accepted": False},
        {"accepted": 1},
        {"version": "old"},
        {"document_hash": "sha256:" + "0" * 64},
    ):
        arguments = {
            "version": document["version"],
            "document_hash": document["sha256"],
            "accepted": True,
            **changes,
        }
        with pytest.raises((PermissionError, ValueError)):
            service.accept_consent(invitation, **arguments)
    grant = service.accept_consent(
        invitation, version=document["version"], document_hash=document["sha256"], accepted=True
    )
    assert grant.session_token != grant.withdrawal_token != invitation
    with pytest.raises(PermissionError):
        service.accept_consent(
            invitation, version=document["version"], document_hash=document["sha256"], accepted=True
        )
    assert service.assignments(grant.session_token)
    assert not service.export(OPERATOR)["rows"]


def test_ownership_prompt_disclosure_and_media_are_enforced_server_side(system):
    service, _, _, plan, slots = system
    first = accept(service, slots[0])
    second = accept(service, slots[1], PERSON_B)
    owned = [item for item in plan["assignments"] if item["rater_slot"] == slots[0]]
    original = next(
        item for item in owned if item["stages"][0] == "blind-recognition" and not item["repeat_of"]
    )
    identifier = original["assignment_id"]
    view = service.view(first.session_token, identifier)
    assert view["prompt"] is None
    serialized = json.dumps(view)
    assert all(
        word not in serialized
        for word in ("restricted-", "repeat_of", "Private synthetic", "rater_slot")
    )
    assert service.media(first.session_token, identifier, view["image_ids"][0]).startswith(
        b"\x89PNG"
    )
    for operation in (
        lambda: service.view(second.session_token, identifier),
        lambda: service.media(second.session_token, identifier, view["image_ids"][0]),
        lambda: service.submit(
            second.session_token, identifier, "blind-recognition", RESPONSES["blind-recognition"]
        ),
        lambda: service.media(first.session_token, identifier, "../../restricted/study-plan"),
    ):
        with pytest.raises(PermissionError):
            operation()
    service.submit(
        first.session_token, identifier, "blind-recognition", RESPONSES["blind-recognition"]
    )
    with pytest.raises(PermissionError, match="ready"):
        service.view(first.session_token, identifier)
    for item in owned:
        if "blind-recognition" in item["stages"] and item["assignment_id"] != identifier:
            service.submit(
                first.session_token,
                item["assignment_id"],
                "blind-recognition",
                RESPONSES["blind-recognition"],
            )
    assert (
        service.view(first.session_token, identifier)["prompt"]
        == "Private synthetic pelican prompt."
    )


def test_complete_durable_exchange_reuses_existing_validator_and_survives_restart(system):
    service, options, _, plan, slots = system
    grant = accept(service, slots[0])
    finish(service, grant.session_token, plan, slots[0])
    first = service.export(OPERATOR)
    reopened = HumanCollectionV2(**options)
    assert reopened.export(OPERATOR) == first
    assert first["validation"]["valid"] and not first["validation"]["complete"]
    assert first["rows"] and not first["collection_authorized"]
    assert not first["empirical_release_claim_permitted"]
    raw = (options["directory"] / "responses.sqlite3").read_bytes()
    assert all(
        value.encode() not in raw
        for value in (PERSON_A, OPERATOR, grant.session_token, grant.withdrawal_token)
    )
    assert SERVER_KEY not in raw and PSEUDONYM_KEY not in raw


@pytest.mark.parametrize("prepared", ["two-panels"], indirect=True)
def test_same_task_blind_prefix_is_locked_across_panels(system):
    service, _, _, plan, _ = system
    selected = {
        panel: min(item["rater_slot"] for item in plan["assignments"] if item["panel"] == panel)
        for panel in ("public", "expert")
    }
    invitation = service.invite(
        OPERATOR, participant_reference=PERSON_A, rater_slots=list(selected.values())
    )
    document = service.consent_document(invitation)
    grant = service.accept_consent(
        invitation, version=document["version"], document_hash=document["sha256"], accepted=True
    )
    owned = [item for item in plan["assignments"] if item["rater_slot"] in selected.values()]
    for item in owned:
        if item["panel"] == "public" and "blind-recognition" in item["stages"]:
            service.submit(
                grant.session_token,
                item["assignment_id"],
                "blind-recognition",
                RESPONSES["blind-recognition"],
            )
    original = next(item for item in owned if item["panel"] == "public" and not item["repeat_of"])
    with pytest.raises(PermissionError, match="prompt disclosure"):
        service.view(grant.session_token, original["assignment_id"])
    with pytest.raises(PermissionError, match="prompt disclosure"):
        service.submit(
            grant.session_token,
            original["assignment_id"],
            "prompt-aware-criteria",
            RESPONSES["prompt-aware-criteria"],
        )
    for item in owned:
        if item["panel"] == "expert" and "blind-recognition" in item["stages"]:
            assert service.view(grant.session_token, item["assignment_id"])["prompt"] is None
            service.submit(
                grant.session_token,
                item["assignment_id"],
                "blind-recognition",
                RESPONSES["blind-recognition"],
            )
    assert service.view(grant.session_token, original["assignment_id"])["prompt"]
    for stage in ("prompt-aware-criteria", "pairwise-preference"):
        for item in owned:
            if stage in item["stages"]:
                service.submit(grant.session_token, item["assignment_id"], stage, RESPONSES[stage])
    assert service.export(OPERATOR)["validation"]["valid"]


def test_standalone_synthetic_qualification_has_real_receipt_and_never_overwrites(tmp_path):
    root = Path(__file__).resolve().parents[2]
    output = tmp_path / "qualification"
    command = [
        sys.executable,
        str(root / "scripts/qualify_human_collection_v2.py"),
        "--output",
        str(output),
    ]
    completed = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
    assert completed.returncode == 0, completed.stderr
    receipt_path = output / "qualification.json"
    original_bytes = receipt_path.read_bytes()
    receipt = json.loads(original_bytes)
    assert receipt["passed"] and receipt["synthetic_only"]
    assert not receipt["production_qualified"] and not receipt["collection_authorized"]
    assert receipt["real_participants"] == receipt["model_calls"] == 0
    assert receipt["synthetic_records_before_withdrawal"] == 22
    assert (
        receipt["synthetic_records_after_withdrawal"] + receipt["withdrawal"]["responses_erased"]
        == 22
    )
    repeated = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
    assert repeated.returncode != 0
    assert receipt_path.read_bytes() == original_bytes


@pytest.mark.parametrize("failure", ["extra-contact", "boolean", "overflow", "too-long", "nested"])
def test_invalid_response_never_partially_commits(system, failure):
    service, _, _, plan, slots = system
    grant = accept(service, slots[0])
    item = next(
        item
        for item in plan["assignments"]
        if item["rater_slot"] == slots[0] and not item["repeat_of"]
    )
    response = dict(RESPONSES["blind-recognition"])
    if failure == "extra-contact":
        response["email"] = "synthetic@example.invalid"
    elif failure == "boolean":
        response["recognition_confidence"] = True
    elif failure == "overflow":
        response["recognition_confidence"] = 10**400
    elif failure == "too-long":
        response["animal_open_text"] = "x" * 100_000
    else:
        response["animal_open_text"] = {"email": "synthetic@example.invalid"}
    before = service.audit(OPERATOR)
    with pytest.raises(ValueError):
        service.submit(grant.session_token, item["assignment_id"], "blind-recognition", response)
    assert service.audit(OPERATOR) == before
    assert not service.export(OPERATOR)["rows"]


def test_duplicate_concurrent_submission_is_exactly_once_and_conflict_fails(system):
    service, _, _, plan, slots = system
    grant = accept(service, slots[0])
    item = next(
        item
        for item in plan["assignments"]
        if item["rater_slot"] == slots[0] and not item["repeat_of"]
    )

    def submit():
        return service.submit(
            grant.session_token,
            item["assignment_id"],
            "blind-recognition",
            RESPONSES["blind-recognition"],
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        receipts = list(pool.map(lambda _: submit(), range(2)))
    assert receipts[0] == receipts[1]
    assert len(service.export(OPERATOR)["rows"]) == 1
    with pytest.raises(ValueError, match="locked"):
        service.submit(
            grant.session_token,
            item["assignment_id"],
            "blind-recognition",
            {**RESPONSES["blind-recognition"], "animal_open_text": "changed"},
        )


@pytest.mark.parametrize("kind", ["idle", "absolute", "backwards"])
def test_session_expiry_and_clock_regression_fail_closed(system, kind):
    service, _, clock, _, slots = system
    grant = accept(service, slots[0])
    if kind == "idle":
        clock[0] += 10
    elif kind == "backwards":
        clock[0] -= 1
    else:
        for _ in range(11):
            clock[0] += 5
            service.assignments(grant.session_token)
        clock[0] += 5
    with pytest.raises(PermissionError):
        service.assignments(grant.session_token)


def test_withdrawal_after_session_expiry_erases_only_its_owner_and_is_idempotent(system):
    service, options, clock, plan, slots = system
    first = accept(service, slots[0])
    second = accept(service, slots[1], PERSON_B)
    finish(service, first.session_token, plan, slots[0])
    finish(service, second.session_token, plan, slots[1])
    before = service.export(OPERATOR)["rows"]
    first_hash = next(
        row["rater_hash"]
        for row in before
        if row["assignment_id"] in service.assignments(first.session_token)
    )
    clock[0] += 61
    withdrawn = service.withdraw(first.withdrawal_token)
    assert withdrawn["responses_erased"] == sum(row["rater_hash"] == first_hash for row in before)
    assert service.withdraw(first.withdrawal_token) == withdrawn
    after = HumanCollectionV2(**options).export(OPERATOR)["rows"]
    assert after and all(row["rater_hash"] != first_hash for row in after)
    with pytest.raises(PermissionError):
        service.assignments(first.session_token)
    with pytest.raises(PermissionError):
        service.invite(OPERATOR, participant_reference=PERSON_A, rater_slots=[slots[0]])
    assert first_hash.encode() not in (options["directory"] / "responses.sqlite3").read_bytes()


def test_withdrawal_cannot_use_session_or_operator_token_and_expires(system):
    service, _, clock, _, slots = system
    grant = accept(service, slots[0])
    for token in (grant.session_token, OPERATOR, "x" * 43):
        with pytest.raises(PermissionError):
            service.withdraw(token)
    clock[0] += 100
    with pytest.raises(PermissionError):
        service.withdraw(grant.withdrawal_token)


def test_store_permissions_key_binding_and_audit_tampering_fail_closed(system):
    service, options, _, _, slots = system
    grant = accept(service, slots[0])
    database = options["directory"] / "responses.sqlite3"
    assert options["directory"].stat().st_mode & 0o077 == 0
    assert database.stat().st_mode & 0o077 == 0
    for field in ("server_key", "pseudonym_key"):
        with pytest.raises(PermissionError):
            HumanCollectionV2(**{**options, field: b"wrong-key-material-not-for-production-2026"})
    with closing(sqlite3.connect(database)) as connection:
        with pytest.raises(sqlite3.DatabaseError):
            connection.execute("DELETE FROM events")
        with pytest.raises(sqlite3.DatabaseError):
            connection.execute("UPDATE events SET kind='changed'")
    anchor = service.audit(OPERATOR)
    assert anchor["events"] == 2
    assert service.audit(OPERATOR, expected_anchor=anchor) == anchor
    with pytest.raises(PermissionError):
        service.audit("wrong")
    with pytest.raises(PermissionError):
        service.export(grant.session_token)
    database.chmod(0o644)
    with pytest.raises(PermissionError):
        HumanCollectionV2(**options)


def test_invitation_expiry_and_slot_ownership_and_private_bundle_changes(system):
    service, options, clock, _, slots = system
    invitation = service.invite(OPERATOR, participant_reference=PERSON_A, rater_slots=[slots[0]])
    with pytest.raises(PermissionError):
        service.invite(OPERATOR, participant_reference=PERSON_B, rater_slots=[slots[0]])
    with pytest.raises(PermissionError):
        service.invite(OPERATOR, participant_reference=PERSON_B, rater_slots=slots)
    with pytest.raises(ValueError):
        service.invite(
            OPERATOR, participant_reference="synthetic@example.invalid", rater_slots=[slots[1]]
        )
    with pytest.raises(PermissionError):
        service.invite("wrong", participant_reference=PERSON_B, rater_slots=[slots[1]])
    clock[0] += 20
    with pytest.raises(PermissionError):
        service.consent_document(invitation)
    path = options["bundle_directory"] / "restricted/study-plan.json"
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="bundle"):
        HumanCollectionV2(**options)


def test_consent_failure_rolls_back_credential_issuance_and_consumption(system, monkeypatch):
    service, _, _, _, slots = system
    invitation = service.invite(OPERATOR, participant_reference=PERSON_A, rater_slots=[slots[0]])
    document = service.consent_document(invitation)
    before = service.audit(OPERATOR)
    original = service._append_event

    def interrupted(*args):
        raise RuntimeError("synthetic transaction interruption")

    monkeypatch.setattr(service, "_append_event", interrupted)
    with pytest.raises(RuntimeError):
        service.accept_consent(
            invitation, version=document["version"], document_hash=document["sha256"], accepted=True
        )
    assert service.audit(OPERATOR) == before
    assert service.consent_document(invitation) == document
    monkeypatch.setattr(service, "_append_event", original)
    grant = service.accept_consent(
        invitation, version=document["version"], document_hash=document["sha256"], accepted=True
    )
    assert service.assignments(grant.session_token)


def test_real_process_exit_mid_response_transaction_recovers_without_partial_stage(system):
    service, options, clock, plan, slots = system
    grant = accept(service, slots[0])
    item = next(
        item
        for item in plan["assignments"]
        if item["rater_slot"] == slots[0] and not item["repeat_of"]
    )
    before = service.audit(OPERATOR)
    request = {
        "directory": str(options["directory"]),
        "bundle_directory": str(options["bundle_directory"]),
        "expected_manifest_hash": options["expected_manifest_hash"],
        "consent": {
            "version": "synthetic-consent-v2",
            "text": options["consent"].text,
            "session_seconds": 60,
            "idle_seconds": 10,
            "invitation_seconds": 20,
            "withdrawal_seconds": 100,
        },
        "server_key": SERVER_KEY.hex(),
        "pseudonym_key": PSEUDONYM_KEY.hex(),
        "operator_token": OPERATOR,
        "now": clock[0],
        "session": grant.session_token,
        "assignment": item["assignment_id"],
        "response": RESPONSES["blind-recognition"],
    }
    program = """
import json, os, sys
from pelicanbench.human_collection_v2 import ConsentDocument, HumanCollectionV2
data = json.load(sys.stdin)
service = HumanCollectionV2(directory=data['directory'], bundle_directory=data['bundle_directory'],
    expected_manifest_hash=data['expected_manifest_hash'], consent=ConsentDocument(**data['consent']),
    server_key=bytes.fromhex(data['server_key']), pseudonym_key=bytes.fromhex(data['pseudonym_key']),
    operator_token=data['operator_token'], clock=lambda: data['now'])
service._append_event = lambda *args: os._exit(41)
service.submit(data['session'], data['assignment'], 'blind-recognition', data['response'])
"""
    executed = subprocess.run(
        [sys.executable, "-c", program],
        input=json.dumps(request),
        text=True,
        capture_output=True,
        timeout=10,
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[2] / "src")},
    )
    assert executed.returncode == 41, executed.stderr
    reopened = HumanCollectionV2(**options)
    assert reopened.audit(OPERATOR) == before
    assert not reopened.export(OPERATOR)["rows"]
    assert (
        reopened.view(grant.session_token, item["assignment_id"])["next_stage"]
        == "blind-recognition"
    )
    reopened.submit(
        grant.session_token,
        item["assignment_id"],
        "blind-recognition",
        RESPONSES["blind-recognition"],
    )
    assert len(reopened.export(OPERATOR)["rows"]) == 1


def test_concurrent_withdrawal_and_submission_cannot_resurrect_responses(system):
    service, _, _, plan, slots = system
    grant = accept(service, slots[0])
    item = next(
        item
        for item in plan["assignments"]
        if item["rater_slot"] == slots[0] and not item["repeat_of"]
    )

    def submit():
        try:
            service.submit(
                grant.session_token,
                item["assignment_id"],
                "blind-recognition",
                RESPONSES["blind-recognition"],
            )
            return "committed-before-withdrawal"
        except PermissionError:
            return "revoked-before-submit"

    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = pool.submit(submit)
        erased = pool.submit(service.withdraw, grant.withdrawal_token).result()
        outcome = pending.result()
    assert erased["responses_erased"] == int(outcome == "committed-before-withdrawal")
    assert service.export(OPERATOR)["rows"] == []
    with pytest.raises(PermissionError):
        service.submit(
            grant.session_token,
            item["assignment_id"],
            "blind-recognition",
            RESPONSES["blind-recognition"],
        )


def test_repeat_and_pair_prerequisites_reject_early_disclosure(system):
    service, _, _, plan, slots = system
    grant = accept(service, slots[0])
    owned = [item for item in plan["assignments"] if item["rater_slot"] == slots[0]]
    for item in owned:
        if item["repeat_of"] or item["stages"] == ["pairwise-preference"]:
            with pytest.raises(PermissionError, match="ready"):
                service.view(grant.session_token, item["assignment_id"])
            with pytest.raises(PermissionError, match="ready"):
                service.submit(
                    grant.session_token,
                    item["assignment_id"],
                    item["stages"][0],
                    RESPONSES[item["stages"][0]],
                )
    assert service.export(OPERATOR)["rows"] == []


def test_raw_response_rewrite_and_delete_are_denied_and_anchor_detects_rollback(system, tmp_path):
    service, options, _, plan, slots = system
    grant = accept(service, slots[0])
    database = options["directory"] / "responses.sqlite3"
    old = tmp_path / "previous.sqlite3"
    shutil.copy2(database, old)
    item = next(
        item
        for item in plan["assignments"]
        if item["rater_slot"] == slots[0] and not item["repeat_of"]
    )
    service.submit(
        grant.session_token,
        item["assignment_id"],
        "blind-recognition",
        RESPONSES["blind-recognition"],
    )
    anchor = service.audit(OPERATOR)
    with closing(sqlite3.connect(database)) as connection:
        with pytest.raises(sqlite3.DatabaseError):
            connection.execute("UPDATE responses SET record='{}'")
        with pytest.raises(sqlite3.DatabaseError):
            connection.execute("DELETE FROM responses")
    shutil.copy2(old, database)
    reopened = HumanCollectionV2(**options)
    with pytest.raises(PermissionError, match="anchor"):
        reopened.audit(OPERATOR, expected_anchor=anchor)


def test_drop_trigger_or_audit_edit_is_detected_on_reopening(system):
    _, options, _, _, _ = system
    with closing(sqlite3.connect(options["directory"] / "responses.sqlite3")) as connection:
        connection.execute("DROP TRIGGER events_no_update")
        connection.commit()
    with pytest.raises(PermissionError, match="schema"):
        HumanCollectionV2(**options)


@pytest.mark.parametrize("operation", ["audit", "export", "view", "submit"])
def test_public_receipt_recomputation_cannot_substitute_keyed_response_event(system, operation):
    service, options, _, plan, slots = system
    grant = accept(service, slots[0])
    item = next(
        item
        for item in plan["assignments"]
        if item["rater_slot"] == slots[0] and not item["repeat_of"]
    )
    identifier = item["assignment_id"]
    service.submit(
        grant.session_token, identifier, "blind-recognition", RESPONSES["blind-recognition"]
    )
    anchor = service.audit(OPERATOR)
    with closing(sqlite3.connect(options["directory"] / "responses.sqlite3")) as connection:
        record = json.loads(
            connection.execute(
                "SELECT record FROM responses WHERE assignment_id=?", (identifier,)
            ).fetchone()[0]
        )
        record["response"]["animal_open_text"] = "substituted response without the server key"
        public_session = CalibrationSession(identifier, item["artifact_id"], tuple(item["stages"]))
        record["receipt"] = public_session.submit("blind-recognition", record["response"]).as_dict()
        trigger = connection.execute(
            "SELECT sql FROM sqlite_master WHERE name='responses_no_update'"
        ).fetchone()[0]
        connection.execute("DROP TRIGGER responses_no_update")
        connection.execute(
            "UPDATE responses SET record=? WHERE assignment_id=?",
            (canonical_json(record), identifier),
        )
        connection.execute(trigger)
        connection.commit()
    operations = {
        "audit": lambda: service.audit(OPERATOR, expected_anchor=anchor),
        "export": lambda: service.export(OPERATOR),
        "view": lambda: service.view(grant.session_token, identifier),
        "submit": lambda: service.submit(
            grant.session_token, identifier, "blind-recognition", record["response"]
        ),
    }
    with pytest.raises(PermissionError, match=r"response.*event"):
        operations[operation]()


@pytest.mark.parametrize("column", ["event_sequence", "rater_hash"])
def test_retained_response_cannot_be_rebound_to_another_event_or_owner(system, column):
    service, options, _, plan, slots = system
    grant = accept(service, slots[0])
    item = next(
        item
        for item in plan["assignments"]
        if item["rater_slot"] == slots[0] and not item["repeat_of"]
    )
    service.submit(
        grant.session_token,
        item["assignment_id"],
        "blind-recognition",
        RESPONSES["blind-recognition"],
    )
    with closing(sqlite3.connect(options["directory"] / "responses.sqlite3")) as connection:
        trigger = connection.execute(
            "SELECT sql FROM sqlite_master WHERE name='responses_no_update'"
        ).fetchone()[0]
        connection.execute("DROP TRIGGER responses_no_update")
        if column == "event_sequence":
            connection.execute("UPDATE responses SET event_sequence=1")
        else:
            connection.execute("UPDATE responses SET rater_hash=?", ("0" * 64,))
        connection.execute(trigger)
        connection.commit()
    with pytest.raises(PermissionError, match=r"response.*event"):
        service.audit(OPERATOR)


@pytest.mark.parametrize("operation", ["audit", "export"])
def test_direct_response_deletion_cannot_preserve_authenticated_state(system, operation):
    service, options, _, plan, slots = system
    grant = accept(service, slots[0])
    item = next(
        item
        for item in plan["assignments"]
        if item["rater_slot"] == slots[0] and not item["repeat_of"]
    )
    service.submit(
        grant.session_token,
        item["assignment_id"],
        "blind-recognition",
        RESPONSES["blind-recognition"],
    )
    anchor = service.audit(OPERATOR)
    with closing(sqlite3.connect(options["directory"] / "responses.sqlite3")) as connection:
        trigger = connection.execute(
            "SELECT sql FROM sqlite_master WHERE name='responses_withdrawal_only'"
        ).fetchone()[0]
        connection.execute("DROP TRIGGER responses_withdrawal_only")
        connection.execute("DELETE FROM responses")
        connection.execute(trigger)
        connection.commit()
    with pytest.raises(PermissionError, match="authenticated state"):
        if operation == "audit":
            service.audit(OPERATOR, expected_anchor=anchor)
        else:
            service.export(OPERATOR)


def test_direct_session_expiry_edits_cannot_revive_a_bearer(system):
    service, options, clock, _, slots = system
    grant = accept(service, slots[0])
    clock[0] += 61
    with pytest.raises(PermissionError, match="expired"):
        service.assignments(grant.session_token)
    with closing(sqlite3.connect(options["directory"] / "responses.sqlite3")) as connection:
        connection.execute(
            "UPDATE sessions SET last_seen=?, expires_at=?", (int(clock[0]), int(clock[0] + 60))
        )
        connection.commit()
    with pytest.raises(PermissionError, match="authenticated state"):
        service.assignments(grant.session_token)


def test_external_anchor_binds_session_state_even_when_event_head_is_unchanged(system, tmp_path):
    service, options, clock, _, slots = system
    grant = accept(service, slots[0])
    previous = service.audit(OPERATOR)
    database = options["directory"] / "responses.sqlite3"
    snapshot = tmp_path / "before-session-activity.sqlite3"
    shutil.copy2(database, snapshot)
    clock[0] += 5
    service.assignments(grant.session_token)
    current = service.audit(OPERATOR)
    assert current["head_hash"] == previous["head_hash"]
    assert current["events"] == previous["events"]
    assert current["state_hmac_sha256"] != previous["state_hmac_sha256"]
    shutil.copy2(snapshot, database)
    reopened = HumanCollectionV2(**options)
    with pytest.raises(PermissionError, match="anchor"):
        reopened.audit(OPERATOR, expected_anchor=current)


@pytest.mark.parametrize("target", ["consent", "allocation", "withdrawal-window", "revocation"])
def test_authenticated_state_rejects_other_authorization_mutations(system, target):
    service, options, _, _, slots = system
    grant = accept(service, slots[0])
    if target == "revocation":
        service.withdraw(grant.withdrawal_token)
    mutations = {
        "consent": "UPDATE consents SET accepted_at=0",
        "allocation": "UPDATE allocations SET rater_hash='substituted-owner'",
        "withdrawal-window": "UPDATE withdrawal_capabilities SET expires_at=expires_at+86400",
        "revocation": "DELETE FROM revoked_subjects",
    }
    with closing(sqlite3.connect(options["directory"] / "responses.sqlite3")) as connection:
        connection.execute(mutations[target])
        connection.commit()
    with pytest.raises(PermissionError, match="authenticated state"):
        service.audit(OPERATOR)


@pytest.mark.parametrize(
    "change",
    [
        {"version": "bad version"},
        {"text": ""},
        {"text": "x" * 32769},
        {"session_seconds": True},
        {"idle_seconds": 0},
        {"session_seconds": 90000},
        {"idle_seconds": 61},
    ],
)
def test_consent_policy_bounds_fail_before_store_creation(system, change):
    _, options, _, _, _ = system
    with pytest.raises(ValueError):
        replace(options["consent"], **change)


def test_wrong_consent_or_manifest_and_weak_keys_do_not_open_existing_store(system):
    _, options, _, _, _ = system
    for change in (
        {"consent": replace(options["consent"], version="wrong-version")},
        {"server_key": b"weak"},
        {"server_key": PSEUDONYM_KEY},
        {"expected_manifest_hash": "sha256:" + "0" * 64},
    ):
        with pytest.raises(ValueError):
            HumanCollectionV2(**{**options, **change})
    with pytest.raises(PermissionError):
        HumanCollectionV2(
            **{**options, "consent": replace(options["consent"], text="changed consent body")}
        )
    with pytest.raises(FileExistsError):
        HumanCollectionV2.create(**options)


def test_media_digest_changes_and_unowned_invalid_session_fail_closed(system):
    service, options, _, plan, slots = system
    grant = accept(service, slots[0])
    item = next(
        item
        for item in plan["assignments"]
        if item["rater_slot"] == slots[0] and not item["repeat_of"]
    )
    for token in ("", "x" * 200, "x" * 43, grant.withdrawal_token):
        with pytest.raises(PermissionError):
            service.view(token, item["assignment_id"])
    image_id = item["image_ids"][0]
    path = options["bundle_directory"] / "blinded/media" / f"{image_id}.png"
    path.write_bytes(b"substituted")
    with pytest.raises(ValueError, match="media changed"):
        service.media(grant.session_token, item["assignment_id"], image_id)


def test_slot_input_and_clock_boundaries_do_not_allocate_any_rows(system):
    service, _, clock, _, slots = system
    before = service.audit(OPERATOR)
    for assigned in ([], slots * 33, [slots[0], slots[0]], ["unknown"]):
        with pytest.raises((ValueError, PermissionError)):
            service.invite(OPERATOR, participant_reference=PERSON_A, rater_slots=assigned)
    for value in (float("nan"), float("inf"), -1, 10**400):
        clock[0] = value
        with pytest.raises(ValueError):
            service.invite(OPERATOR, participant_reference=PERSON_A, rater_slots=[slots[0]])
    assert service.audit(OPERATOR) == before


def test_withdrawal_retry_does_not_bypass_clock_or_window(system):
    service, _, clock, _, slots = system
    grant = accept(service, slots[0])
    service.withdraw(grant.withdrawal_token)
    clock[0] -= 1
    with pytest.raises(PermissionError):
        service.withdraw(grant.withdrawal_token)
    clock[0] += 101
    with pytest.raises(PermissionError):
        service.withdraw(grant.withdrawal_token)
