"""Portable recovery and managed erasure retain the original collection boundaries."""

from __future__ import annotations

import json
import os
import runpy
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import asdict
from pathlib import Path

import pytest

from pelicanbench.human_collection_operations_v2 import HumanCollectionOperationsV2
from pelicanbench.human_collection_v2 import HumanCollectionV2

pytestmark = pytest.mark.integration


@pytest.fixture
def exercise(tmp_path: Path, root: Path):
    namespace = runpy.run_path(str(root / "scripts/qualify_human_collection_operations_v2.py"))
    return namespace["prepare"](tmp_path / "exercise")


def accept(exercise, index=0):
    invitation = exercise.service.invite(
        exercise.operator,
        participant_reference=exercise.participants[index],
        rater_slots=[exercise.slots[index]],
    )
    document = exercise.service.consent_document(invitation)
    return exercise.service.accept_consent(
        invitation,
        version=document["version"],
        document_hash=document["sha256"],
        accepted=True,
    )


def reopen(exercise):
    return HumanCollectionOperationsV2(
        **exercise.options,
        expected_anchor=exercise.service.operations_checkpoint(exercise.operator),
    )


def finish(exercise, grant, index=0):
    for stage, response in exercise.responses.items():
        for item in exercise.plan["assignments"]:
            if item["rater_slot"] == exercise.slots[index] and stage in item["stages"]:
                exercise.service.submit(grant.session_token, item["assignment_id"], stage, response)


def rows(exercise):
    return exercise.service.export(exercise.operator)["rows"]


def serialized_options(exercise):
    return {
        key: (
            str(value)
            if isinstance(value, Path)
            else value.hex()
            if isinstance(value, bytes)
            else asdict(value)
            if key == "consent"
            else value
        )
        for key, value in exercise.options.items()
        if key != "clock"
    }


def test_operations_profile_requires_anchor_and_accepts_only_verified_forward_progress(exercise):
    with pytest.raises(PermissionError):
        HumanCollectionV2(**exercise.options)
    with pytest.raises(PermissionError, match="anchor"):
        HumanCollectionOperationsV2(**exercise.options)
    old_anchor = exercise.service.operations_checkpoint(exercise.operator)
    accept(exercise)
    current = HumanCollectionOperationsV2(**exercise.options, expected_anchor=old_anchor)
    assert current.audit(exercise.operator) == exercise.service.audit(exercise.operator)
    with pytest.raises(PermissionError, match="anchor"):
        HumanCollectionOperationsV2(
            **exercise.options, expected_anchor={**old_anchor, "events": -1}
        )


def test_expired_invitation_reissue_preserves_allocation_and_revokes_the_old_capability(exercise):
    service = exercise.service
    old = service.invite(
        exercise.operator,
        participant_reference=exercise.participants[0],
        rater_slots=[exercise.slots[0]],
    )
    exercise.clock[0] += 21
    service = reopen(exercise)
    with pytest.raises(PermissionError):
        service.consent_document(old)
    replacement = service.reissue_invitation(
        exercise.operator, participant_reference=exercise.participants[0]
    )
    with pytest.raises(PermissionError):
        service.consent_document(old)
    document = service.consent_document(replacement)
    grant = service.accept_consent(
        replacement,
        version=document["version"],
        document_hash=document["sha256"],
        accepted=True,
    )
    expected = {
        item["assignment_id"]
        for item in exercise.plan["assignments"]
        if item["rater_slot"] == exercise.slots[0]
    }
    assert set(service.assignments(grant.session_token)) == expected
    with pytest.raises(PermissionError):
        service.reissue_invitation(
            exercise.operator, participant_reference=exercise.participants[0]
        )


@pytest.mark.parametrize("elapsed", [0, 11, 61, 99])
def test_grant_recovery_after_restart_preserves_consent_deadline_and_response_locks(
    exercise, elapsed
):
    old = accept(exercise)
    assignment = next(
        item["assignment_id"]
        for item in exercise.plan["assignments"]
        if item["rater_slot"] == exercise.slots[0]
        and item["repeat_of"] is None
        and "blind-recognition" in item["stages"]
    )
    response = exercise.responses["blind-recognition"]
    receipt = exercise.service.submit(old.session_token, assignment, "blind-recognition", response)
    exercise.clock[0] += elapsed
    service = reopen(exercise)
    new = service.recover_grant(exercise.operator, participant_reference=exercise.participants[0])
    assert new.withdrawal_deadline == old.withdrawal_deadline
    assert new.expires_at <= old.withdrawal_deadline
    assert new.session_token != old.session_token
    assert new.withdrawal_token != old.withdrawal_token
    for operation in (
        lambda: service.assignments(old.session_token),
        lambda: service.withdraw(old.withdrawal_token),
    ):
        with pytest.raises(PermissionError):
            operation()
    assert service.submit(new.session_token, assignment, "blind-recognition", response) == receipt
    with pytest.raises(ValueError, match="locked"):
        service.submit(
            new.session_token,
            assignment,
            "blind-recognition",
            {**response, "recognition_confidence": 79},
        )
    with pytest.raises(PermissionError, match="prompt disclosure"):
        service.submit(
            new.session_token,
            assignment,
            "prompt-aware-criteria",
            exercise.responses["prompt-aware-criteria"],
        )
    exercise.clock[0] = old.withdrawal_deadline
    with pytest.raises(PermissionError):
        service.recover_grant(exercise.operator, participant_reference=exercise.participants[0])


def test_recovery_requires_operator_and_live_known_subject(exercise):
    grant = accept(exercise)
    for method in (exercise.service.reissue_invitation, exercise.service.recover_grant):
        with pytest.raises(PermissionError):
            method(grant.session_token, participant_reference=exercise.participants[0])
        with pytest.raises(PermissionError):
            method(exercise.operator, participant_reference=exercise.participants[1])
        with pytest.raises(ValueError):
            method(exercise.operator, participant_reference="identity@example.invalid")
    exercise.service.withdraw(grant.withdrawal_token)
    for method in (exercise.service.reissue_invitation, exercise.service.recover_grant):
        with pytest.raises(PermissionError):
            method(exercise.operator, participant_reference=exercise.participants[0])


def test_managed_export_and_backup_erasure_preserves_other_active_participant(exercise):
    first, second = accept(exercise), accept(exercise, 1)
    finish(exercise, first)
    finish(exercise, second, 1)
    expected_other = [
        row
        for row in rows(exercise)
        if row["assignment_id"] in exercise.service.assignments(second.session_token)
    ]
    copies = [
        exercise.service.create_managed_copy(exercise.operator, kind=kind)
        for kind in ("export", "backup")
    ]
    for item in copies:
        path = exercise.service.copies_directory / item["filename"]
        assert path.is_file() and path.stat().st_mode & 0o077 == 0
    export = json.loads((exercise.service.copies_directory / copies[0]["filename"]).read_text())
    assert export["rows"] == rows(exercise)
    backup_path = exercise.service.copies_directory / copies[1]["filename"]
    with closing(sqlite3.connect(backup_path.as_uri() + "?mode=ro", uri=True)) as backup:
        assert backup.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert backup.execute("SELECT COUNT(*) FROM responses").fetchone()[0] == len(export["rows"])
    receipt = exercise.service.withdraw(first.withdrawal_token)
    assert receipt["managed_copy_erasure_complete"] is True
    assert receipt["external_copies_erased"] is False
    assert rows(exercise) == expected_other
    assert not any(exercise.service.copies_directory.iterdir())
    assert all(
        item["state"] == "erased"
        for item in exercise.service.managed_copy_status(exercise.operator)["copies"]
    )
    current = reopen(exercise)
    assert current.export(exercise.operator)["rows"] == expected_other
    assert current.withdraw(first.withdrawal_token) == receipt


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE managed_copies SET state='erased'",
        "UPDATE managed_copies SET sha256='forged'",
        "DELETE FROM managed_copy_subjects",
        "DELETE FROM managed_copies",
    ],
)
def test_inventory_tampering_is_rejected_before_any_file_deletion(exercise, change):
    grant = accept(exercise)
    finish(exercise, grant)
    copy = exercise.service.create_managed_copy(exercise.operator, kind="export")
    path = exercise.service.copies_directory / copy["filename"]
    original = path.read_bytes()
    with closing(sqlite3.connect(exercise.service.database)) as connection, connection:
        connection.execute(change)
    for operation in (
        lambda: exercise.service.export(exercise.operator),
        lambda: exercise.service.withdraw(grant.withdrawal_token),
        lambda: exercise.service.operations_checkpoint(exercise.operator),
    ):
        with pytest.raises(PermissionError):
            operation()
    assert path.read_bytes() == original


@pytest.mark.parametrize("substitution", ["symlink", "hardlink", "directory", "bytes"])
def test_unsafe_copy_substitution_never_deletes_outside_scope(exercise, tmp_path, substitution):
    grant = accept(exercise)
    finish(exercise, grant)
    copy = exercise.service.create_managed_copy(exercise.operator, kind="export")
    path = exercise.service.copies_directory / copy["filename"]
    original = path.read_bytes()
    outside = tmp_path / "outside.txt"
    outside.write_bytes(original)
    path.unlink()
    if substitution == "symlink":
        path.symlink_to(outside)
    elif substitution == "hardlink":
        os.link(outside, path)
        path.chmod(0o600)
    elif substitution == "directory":
        path.mkdir(mode=0o700)
    else:
        path.write_bytes(b"changed registered contents")
        path.chmod(0o600)
    with pytest.raises(PermissionError):
        exercise.service.withdraw(grant.withdrawal_token)
    assert outside.read_bytes() == original
    # Active erasure and its authenticated intent commit even when copy deletion fails.
    with closing(sqlite3.connect(exercise.service.database)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM responses").fetchone()[0] == 0
        assert (
            connection.execute("SELECT state FROM managed_copies").fetchone()[0] == "erase_pending"
        )
    with pytest.raises(PermissionError):
        exercise.service.export(exercise.operator)


def test_owned_orphan_from_failed_registration_is_erased_before_next_export(exercise, monkeypatch):
    grant = accept(exercise)
    finish(exercise, grant)
    append = exercise.service._append_event

    def interrupted(connection, kind, payload, now):
        if kind == "managed-copy-created":
            raise RuntimeError("synthetic registration interruption")
        return append(connection, kind, payload, now)

    monkeypatch.setattr(exercise.service, "_append_event", interrupted)
    with pytest.raises(RuntimeError, match="synthetic"):
        exercise.service.create_managed_copy(exercise.operator, kind="export")
    assert list(exercise.service.copies_directory.iterdir())
    monkeypatch.setattr(exercise.service, "_append_event", append)
    assert rows(exercise)
    assert not list(exercise.service.copies_directory.iterdir())
    assert exercise.service.managed_copy_status(exercise.operator)["copies"][0]["state"] == "erased"


def test_empty_owned_orphan_from_first_write_failure_is_erased(exercise, monkeypatch):
    grant = accept(exercise)
    finish(exercise, grant)
    fdopen = os.fdopen

    class FirstWriteInterrupted:
        def __init__(self, descriptor):
            self.descriptor = descriptor

        def __enter__(self):
            return self

        def __exit__(self, *_arguments):
            os.close(self.descriptor)

        def write(self, _payload):
            raise OSError("synthetic first-write interruption")

    def interrupted(descriptor, mode, **arguments):
        return (
            FirstWriteInterrupted(descriptor)
            if mode == "wb"
            else fdopen(descriptor, mode, **arguments)
        )

    monkeypatch.setattr(os, "fdopen", interrupted)
    with pytest.raises(PermissionError, match="unsafe"):
        exercise.service.create_managed_copy(exercise.operator, kind="export")
    orphan = next(exercise.service.copies_directory.iterdir())
    assert orphan.stat().st_size == 0
    monkeypatch.setattr(os, "fdopen", fdopen)
    assert rows(exercise)
    assert not orphan.exists()
    assert exercise.service.managed_copy_status(exercise.operator)["copies"][0]["state"] == "erased"


def test_pending_erasure_restarts_after_original_deadline_without_authorizing_new_withdrawal(
    exercise, monkeypatch
):
    grant = accept(exercise)
    finish(exercise, grant)
    copy = exercise.service.create_managed_copy(exercise.operator, kind="backup")
    path = exercise.service.copies_directory / copy["filename"]
    exercise.clock[0] = grant.withdrawal_deadline - 1
    delete = exercise.service._delete_registered_copy

    def unavailable(_record):
        raise PermissionError("synthetic unlink interruption")

    monkeypatch.setattr(exercise.service, "_delete_registered_copy", unavailable)
    with pytest.raises(PermissionError):
        exercise.service.withdraw(grant.withdrawal_token)
    anchor = exercise.service.operations_checkpoint(exercise.operator)
    assert path.exists()
    monkeypatch.setattr(exercise.service, "_delete_registered_copy", delete)
    exercise.clock[0] = grant.withdrawal_deadline + 10
    current = HumanCollectionOperationsV2(**exercise.options, expected_anchor=anchor)
    assert not path.exists()
    assert current.export(exercise.operator)["rows"] == []
    assert current.managed_copy_status(exercise.operator)["managed_erasure_complete"] is True
    with pytest.raises(PermissionError):
        current.withdraw(grant.withdrawal_token)
    with pytest.raises(PermissionError):
        current.recover_grant(exercise.operator, participant_reference=exercise.participants[0])


def test_old_authentic_backup_cannot_reopen_with_current_independent_anchor(exercise):
    grant = accept(exercise)
    finish(exercise, grant)
    copy = exercise.service.create_managed_copy(exercise.operator, kind="backup")
    old_database = (exercise.service.copies_directory / copy["filename"]).read_bytes()
    exercise.service.withdraw(grant.withdrawal_token)
    anchor = exercise.service.operations_checkpoint(exercise.operator)
    exercise.service.database.write_bytes(old_database)
    with pytest.raises(PermissionError, match="anchor"):
        HumanCollectionOperationsV2(**exercise.options, expected_anchor=anchor)
    with pytest.raises(PermissionError, match="anchor"):
        exercise.service.operations_checkpoint(exercise.operator)


@pytest.mark.parametrize("damage", ["bytes", "truncate", "symlink", "hardlink"])
def test_recovery_journal_damage_refuses_withdrawal_before_copy_deletion(
    exercise, tmp_path, damage
):
    grant = accept(exercise)
    finish(exercise, grant)
    copy = exercise.service.create_managed_copy(exercise.operator, kind="backup")
    path = exercise.service.copies_directory / copy["filename"]
    anchor = exercise.service.operations_checkpoint(exercise.operator)
    tail = max(exercise.service.recovery_directory.iterdir())
    outside = tmp_path / "external-checkpoint.json"
    outside.write_bytes(tail.read_bytes())
    outside.chmod(0o600)
    if damage == "bytes":
        record = json.loads(tail.read_text())
        record["after"]["events"] += 1
        tail.write_text(json.dumps(record))
    elif damage == "truncate":
        tail.unlink()
    else:
        tail.unlink()
        if damage == "symlink":
            tail.symlink_to(outside)
        else:
            os.link(outside, tail)
    for operation in (
        lambda: exercise.service.withdraw(grant.withdrawal_token),
        lambda: exercise.service.export(exercise.operator),
        lambda: exercise.service.operations_checkpoint(exercise.operator),
        lambda: HumanCollectionOperationsV2(**exercise.options, expected_anchor=anchor),
    ):
        with pytest.raises(PermissionError):
            operation()
    assert path.exists() and outside.exists()
    with closing(sqlite3.connect(exercise.service.database)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM responses").fetchone()[0] > 0
        assert connection.execute("SELECT state FROM managed_copies").fetchone()[0] == "active"


def test_journal_ahead_of_uncommitted_database_fails_closed_without_cleanup(exercise, monkeypatch):
    grant = accept(exercise)
    finish(exercise, grant)
    copy = exercise.service.create_managed_copy(exercise.operator, kind="backup")
    path = exercise.service.copies_directory / copy["filename"]
    anchor = exercise.service.operations_checkpoint(exercise.operator)
    append = exercise.service._append_journal

    def interrupted(history, before, after):
        append(history, before, after)
        raise RuntimeError("synthetic interruption between journal fsync and SQLite commit")

    monkeypatch.setattr(exercise.service, "_append_journal", interrupted)
    with pytest.raises(RuntimeError, match="synthetic"):
        exercise.service.withdraw(grant.withdrawal_token)
    assert path.exists()
    with closing(sqlite3.connect(exercise.service.database)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM responses").fetchone()[0] > 0
        assert connection.execute("SELECT state FROM managed_copies").fetchone()[0] == "active"
    for operation in (
        lambda: exercise.service.operations_checkpoint(exercise.operator),
        lambda: exercise.service.export(exercise.operator),
        lambda: HumanCollectionOperationsV2(**exercise.options, expected_anchor=anchor),
    ):
        with pytest.raises(PermissionError, match="anchor"):
            operation()
    assert path.exists()


def test_recovery_journal_directory_symlink_is_rejected(exercise, tmp_path):
    directory = exercise.service.recovery_directory
    outside = tmp_path / "journal-outside"
    directory.rename(outside)
    directory.symlink_to(outside, target_is_directory=True)
    with pytest.raises(PermissionError):
        exercise.service.operations_checkpoint(exercise.operator)
    assert list(outside.iterdir())


def test_open_service_retains_newer_independent_anchor_against_coordinated_rollback(exercise):
    old = accept(exercise)
    old_database = exercise.service.database.read_bytes()
    old_journal = {
        path.name: path.read_bytes() for path in exercise.service.recovery_directory.iterdir()
    }
    exercise.service.recover_grant(
        exercise.operator, participant_reference=exercise.participants[0]
    )
    current = reopen(exercise)
    with pytest.raises(PermissionError):
        current.assignments(old.session_token)
    current.database.write_bytes(old_database)
    for path in current.recovery_directory.iterdir():
        path.unlink()
    for name, payload in old_journal.items():
        path = current.recovery_directory / name
        path.write_bytes(payload)
        path.chmod(0o600)
    for operation in (
        lambda: current.assignments(old.session_token),
        lambda: current.export(exercise.operator),
        lambda: current.operations_checkpoint(exercise.operator),
    ):
        with pytest.raises(PermissionError, match="anchor"):
            operation()


def test_fifo_journal_substitution_is_rejected_without_blocking(exercise):
    anchor = exercise.service.operations_checkpoint(exercise.operator)
    tail = max(exercise.service.recovery_directory.iterdir())
    tail.unlink()
    os.mkfifo(tail, mode=0o600)
    child = """
import json, sys
from pelicanbench.human_collection_operations_v2 import HumanCollectionOperationsV2
from pelicanbench.human_collection_v2 import ConsentDocument
request = json.loads(sys.stdin.read())
options = request["options"]
options["consent"] = ConsentDocument(**options["consent"])
options["server_key"] = bytes.fromhex(options["server_key"])
options["pseudonym_key"] = bytes.fromhex(options["pseudonym_key"])
options["clock"] = lambda: request["clock"]
try:
    HumanCollectionOperationsV2(**options, expected_anchor=request["anchor"])
except PermissionError:
    raise SystemExit(0)
raise SystemExit(1)
"""
    result = subprocess.run(
        [sys.executable, "-c", child],
        input=json.dumps(
            {"options": serialized_options(exercise), "clock": exercise.clock[0], "anchor": anchor}
        ),
        text=True,
        capture_output=True,
        timeout=2,
        check=False,
    )
    assert result.returncode == 0 and result.stdout == "" and result.stderr == ""


def test_copy_creation_racing_withdrawal_cannot_retain_withdrawn_rows(exercise):
    first, second = accept(exercise), accept(exercise, 1)
    finish(exercise, first)
    finish(exercise, second, 1)
    with ThreadPoolExecutor(max_workers=2) as pool:
        created = pool.submit(
            exercise.service.create_managed_copy, exercise.operator, kind="export"
        )
        withdrawn = pool.submit(exercise.service.withdraw, first.withdrawal_token)
        created.result(timeout=10)
        withdrawn.result(timeout=10)
    current_rows = rows(exercise)
    assert current_rows
    for item in exercise.service.managed_copy_status(exercise.operator)["copies"]:
        if item["state"] == "active":
            document = json.loads(
                (exercise.service.copies_directory / item["filename"]).read_text()
            )
            assert document["rows"] == current_rows


@pytest.mark.parametrize("crash_stage", ["before-unlink", "after-unlink"])
def test_real_process_exit_recovers_from_pre_withdrawal_anchor_after_deadline(
    exercise, crash_stage
):
    grant = accept(exercise)
    finish(exercise, grant)
    copy = exercise.service.create_managed_copy(exercise.operator, kind="backup")
    path = exercise.service.copies_directory / copy["filename"]
    anchor = exercise.service.operations_checkpoint(exercise.operator)
    child = """
import json, os, sys
from pelicanbench.human_collection_operations_v2 import HumanCollectionOperationsV2
from pelicanbench.human_collection_v2 import ConsentDocument
request = json.loads(sys.stdin.read())
class Interrupted(HumanCollectionOperationsV2):
    def _delete_registered_copy(self, record):
        if request["crash_stage"] == "before-unlink":
            os._exit(73)
        return super()._delete_registered_copy(record)
    def _append_event(self, connection, kind, payload, now):
        if kind == "managed-copy-erased":
            os._exit(73)
        return super()._append_event(connection, kind, payload, now)
options = request["options"]
options["consent"] = ConsentDocument(**options["consent"])
options["server_key"] = bytes.fromhex(options["server_key"])
options["pseudonym_key"] = bytes.fromhex(options["pseudonym_key"])
options["clock"] = lambda: request["clock"]
service = Interrupted(**options, expected_anchor=request["anchor"])
service.withdraw(request["withdrawal"])
raise SystemExit(74)
"""
    # Synthetic capabilities travel through stdin only, never files, argv or reports.
    result = subprocess.run(
        [sys.executable, "-c", child],
        input=json.dumps(
            {
                "options": serialized_options(exercise),
                "clock": grant.withdrawal_deadline - 1,
                "anchor": anchor,
                "withdrawal": grant.withdrawal_token,
                "crash_stage": crash_stage,
            }
        ),
        text=True,
        capture_output=True,
        timeout=10,
        check=False,
    )
    assert result.returncode == 73 and result.stdout == ""
    assert path.exists() is (crash_stage == "before-unlink")
    with closing(sqlite3.connect(exercise.service.database)) as connection:
        assert (
            connection.execute("SELECT state FROM managed_copies").fetchone()[0] == "erase_pending"
        )
        assert connection.execute("SELECT COUNT(*) FROM responses").fetchone()[0] == 0
    exercise.clock[0] = grant.withdrawal_deadline + 1
    # Only the checkpoint retained before withdrawal survives the child process.
    current = HumanCollectionOperationsV2(**exercise.options, expected_anchor=anchor)
    assert not path.exists()
    assert current.managed_copy_status(exercise.operator)["copies"][0]["state"] == "erased"
    assert current.export(exercise.operator)["rows"] == []


def test_replayed_erased_file_is_removed_before_inherited_operations(exercise):
    grant = accept(exercise)
    finish(exercise, grant)
    copy = exercise.service.create_managed_copy(exercise.operator, kind="export")
    path = exercise.service.copies_directory / copy["filename"]
    original = path.read_bytes()
    exercise.service.withdraw(grant.withdrawal_token)
    path.write_bytes(original)
    path.chmod(0o600)
    assert exercise.service.export(exercise.operator)["rows"] == []
    assert not path.exists()
    assert exercise.service.managed_copy_status(exercise.operator)["copies"][0]["state"] == "erased"


def test_copy_budgets_and_unregistered_files_fail_without_publication(exercise, monkeypatch):
    globals_ = HumanCollectionOperationsV2.create_managed_copy.__globals__
    monkeypatch.setitem(globals_, "MAX_COPY_BYTES", 8)
    with pytest.raises(ValueError, match="budget"):
        exercise.service.create_managed_copy(exercise.operator, kind="export")
    assert not list(exercise.service.copies_directory.iterdir())
    unexpected = exercise.service.copies_directory / "unregistered.txt"
    unexpected.write_text("unowned fixture")
    unexpected.chmod(0o600)
    with pytest.raises(PermissionError):
        exercise.service.export(exercise.operator)
    assert unexpected.read_text() == "unowned fixture"


@pytest.mark.parametrize("copy_id", ["../outside", "/absolute", "a" * 32, "", "x\n"])
def test_unregistered_or_unsafe_copy_identifiers_are_not_deletion_targets(exercise, copy_id):
    with pytest.raises((ValueError, PermissionError)):
        exercise.service.erase_managed_copy(exercise.operator, copy_id)


def test_unknown_files_and_symlinked_managed_directory_fail_closed(exercise, tmp_path):
    directory = exercise.service.copies_directory
    outside = tmp_path / "outside"
    outside.mkdir()
    directory.rmdir()
    directory.symlink_to(outside, target_is_directory=True)
    with pytest.raises(PermissionError):
        exercise.service.export(exercise.operator)
    assert list(outside.iterdir()) == []


def test_qualification_receipt_is_synthetic_and_does_not_claim_external_erasure(root, tmp_path):
    namespace = runpy.run_path(str(root / "scripts/qualify_human_collection_operations_v2.py"))
    result = namespace["qualify"](tmp_path / "qualification")
    assert result["passed"] is True
    assert result["real_participants"] == 0
    assert result["production_qualified"] is False
    assert result["external_copies_erased"] is False
    assert result["collection_authorized"] is False
    assert result["source_hashes"]
