"""Synthetic operations-profile qualification at the existing ASGI boundary.

No network listener, external identity, hosted service or backup restore is used.
"""

from __future__ import annotations

import json
import runpy
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from pelicanbench.human_collection_http_v2 import CollectionHTTPPolicy, HumanCollectionHTTPV2
from pelicanbench.human_collection_operations_v2 import HumanCollectionOperationsV2
from pelicanbench.io import file_hash, read_json

pytestmark = pytest.mark.integration


def test_operations_profile_http_recovery_and_managed_withdrawal(root: Path, tmp_path: Path):
    operations = runpy.run_path(str(root / "scripts/qualify_human_collection_operations_v2.py"))
    http = runpy.run_path(str(root / "tests/integration/test_human_collection_http_v2.py"))
    exercise = operations["prepare"](tmp_path / "exercise")
    request, consent = http["request"], http["consent"]
    service, operator = exercise.service, exercise.operator
    assets = root / "hf/human-calibration/collection-v2"
    policy = CollectionHTTPPolicy(origin=http["ORIGIN"], enabled=True)
    app = HumanCollectionHTTPV2(service, assets=assets, policy=policy)
    grants = [
        consent(
            app,
            service.invite(operator, participant_reference=participant, rater_slots=[slot]),
        )
        for participant, slot in zip(exercise.participants, exercise.slots, strict=True)
    ]
    assert len(grants) == 2

    # Reuse the prepared study's stage order and canonical fictional responses.
    for index, grant in enumerate(grants):
        for stage, response in exercise.responses.items():
            for item in exercise.plan["assignments"]:
                if item["rater_slot"] == exercise.slots[index] and stage in item["stages"]:
                    status, _, _ = request(
                        app,
                        f"/api/assignments/{item['assignment_id']}/responses",
                        method="POST",
                        token=grant["session_token"],
                        value={"stage": stage, "response": response},
                    )
                    assert status == 200
    before = service.export(operator)
    assert before["validation"]["valid"] and before["validation"]["complete"]
    assert before["collection_authorized"] is False
    second_ids = set(service.assignments(grants[1]["session_token"]))
    expected_other = [row for row in before["rows"] if row["assignment_id"] in second_ids]
    assert 0 < len(expected_other) < len(before["rows"])
    retained_response = next(
        row
        for row in before["rows"]
        if row["assignment_id"] not in second_ids and row["stage"] == "blind-recognition"
    )

    copies = [service.create_managed_copy(operator, kind=kind) for kind in ("export", "backup")]
    paths = [service.copies_directory / copy["filename"] for copy in copies]
    for copy, path in zip(copies, paths, strict=True):
        assert path.is_file() and path.stat().st_mode & 0o077 == 0
        assert path.stat().st_size == copy["byte_length"]
        assert file_hash(path) == copy["sha256"]
    assert read_json(paths[0])["rows"] == before["rows"]
    with closing(sqlite3.connect(paths[1].as_uri() + "?mode=ro", uri=True)) as backup:
        assert backup.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert backup.execute("SELECT COUNT(*) FROM responses").fetchone()[0] == len(before["rows"])

    # Retain the checkpoint outside both the active store and its forward journal.
    # Reopening the same intact store is restart evidence, not snapshot restoration.
    anchor_path = tmp_path / "retained-anchor.json"
    anchor_path.touch(mode=0o600)
    anchor_path.write_text(json.dumps(service.operations_checkpoint(operator)), encoding="utf-8")
    exercise.clock[0] += 61
    service = HumanCollectionOperationsV2(
        **exercise.options, expected_anchor=read_json(anchor_path)
    )
    app = HumanCollectionHTTPV2(service, assets=assets, policy=policy)
    assert request(app, "/api/assignments", token=grants[0]["session_token"])[0] == 403
    recovered = service.recover_grant(operator, participant_reference=exercise.participants[0])
    assert recovered.withdrawal_deadline == grants[0]["withdrawal_deadline"]
    assert exercise.clock[0] < recovered.expires_at <= recovered.withdrawal_deadline
    assert recovered.session_token != grants[0]["session_token"]
    assert recovered.withdrawal_token != grants[0]["withdrawal_token"]
    assert request(app, "/api/assignments", token=grants[0]["session_token"])[0] == 403
    assert (
        request(app, "/api/withdraw", method="POST", token=grants[0]["withdrawal_token"], value={})[
            0
        ]
        == 403
    )
    status, _, assignments = request(app, "/api/assignments", token=recovered.session_token)
    assert status == 200 and retained_response["assignment_id"] in assignments["assignment_ids"]
    status, _, replayed = request(
        app,
        f"/api/assignments/{retained_response['assignment_id']}/responses",
        method="POST",
        token=recovered.session_token,
        value={"stage": retained_response["stage"], "response": retained_response["response"]},
    )
    assert status == 200 and replayed == retained_response["receipt"]

    status, _, receipt = request(
        app, "/api/withdraw", method="POST", token=recovered.withdrawal_token, value={}
    )
    assert status == 200 and receipt["managed_copy_erasure_complete"] is True
    assert receipt["external_copies_erased"] is False
    assert receipt["responses_erased"] == len(before["rows"]) - len(expected_other)
    assert all(not path.exists() for path in paths)
    assert not any(service.copies_directory.iterdir())
    copy_status = service.managed_copy_status(operator)
    assert copy_status["managed_erasure_complete"] is True
    assert len(copy_status["copies"]) == 2
    assert all(copy["state"] == "erased" for copy in copy_status["copies"])
    after = service.export(operator)
    assert after["rows"] == expected_other and after["validation"]["valid"]

    anchor_path.write_text(json.dumps(service.operations_checkpoint(operator)), encoding="utf-8")
    service = HumanCollectionOperationsV2(
        **exercise.options, expected_anchor=read_json(anchor_path)
    )
    app = HumanCollectionHTTPV2(service, assets=assets, policy=policy)
    status, _, retry = request(
        app, "/api/withdraw", method="POST", token=recovered.withdrawal_token, value={}
    )
    assert status == 200 and retry == receipt
    assert request(app, "/api/assignments", token=recovered.session_token)[0] == 403
    assert service.export(operator)["rows"] == expected_other
    assert all(not path.exists() for path in paths)

    exercise.clock[0] = recovered.withdrawal_deadline
    assert (
        request(app, "/api/withdraw", method="POST", token=recovered.withdrawal_token, value={})[0]
        == 403
    )
    with pytest.raises(PermissionError, match="original window"):
        service.recover_grant(operator, participant_reference=exercise.participants[1])
