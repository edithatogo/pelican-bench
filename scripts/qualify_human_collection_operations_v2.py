#!/usr/bin/env python3
"""Qualify portable collection operations with generated identities and images only."""

from __future__ import annotations

import argparse
import json
import platform
import secrets
import sqlite3
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image

from pelicanbench.human_collection_operations_v2 import HumanCollectionOperationsV2
from pelicanbench.human_collection_v2 import ConsentDocument, HumanCollectionV2, SessionGrant
from pelicanbench.human_study_exchange import prepare_human_calibration_study
from pelicanbench.io import content_hash, file_hash, read_json

ROOT = Path(__file__).resolve().parents[1]
RESPONSES: dict[str, dict[str, Any]] = {
    "blind-recognition": {
        "animal_open_text": "synthetic bird",
        "mobile_object_open_text": "synthetic bicycle",
        "relation_open_text": "synthetic riding relation",
        "recognition_confidence": 80,
    },
    "prompt-aware-criteria": {
        "animal_defects": "none in this synthetic example",
        "object_defects": "none in this synthetic example",
        "interaction_defects": "none in this synthetic example",
        "animal_rating_1_to_5": 4,
        "object_rating_1_to_5": 4,
        "interaction_rating_1_to_5": 4,
        "criterion_confidence": 80,
    },
    "pairwise-preference": {"pairwise_winner": "tie"},
}


@dataclass
class SyntheticOperations:
    service: HumanCollectionOperationsV2 = field(repr=False)
    options: dict[str, Any] = field(repr=False)
    operator: str = field(repr=False)
    participants: list[str] = field(repr=False)
    slots: list[str] = field(repr=False)
    plan: dict[str, Any] = field(repr=False)
    responses: dict[str, dict[str, Any]] = field(repr=False)
    clock: list[float]


def prepare(output: Path) -> SyntheticOperations:
    """Create new fictional material, never load a real study or external credential."""
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    media = output / "images"
    media.mkdir()
    candidates: list[dict[str, Any]] = []
    artifacts: list[dict[str, Any]] = []
    for index in range(2):
        path = media / f"synthetic-{index}.png"
        Image.new("RGB", (8, 8), (50 + 70 * index, 90, 120)).save(path)
        candidates.append(
            {
                "artifact_id": path.stem,
                "task_id": "synthetic-task",
                "scenario_id": "synthetic-task",
                "model_id": f"synthetic-system-{index}",
                "interface_stratum": "svg",
                "animal_id": "pelican",
                "automatic_score": 0.2 + 0.5 * index,
                "judge_disagreement": 0.3,
                "valid": True,
            }
        )
        artifacts.append(
            {
                "artifact_id": path.stem,
                "task_id": "synthetic-task",
                "path": path.name,
                "sha256": file_hash(path),
                "byte_length": path.stat().st_size,
                "media_type": "image/png",
                "prompt": "Synthetic private prompt; not an empirical evaluation output.",
            }
        )
    protocol, governance = output / "protocol.md", output / "governance.json"
    protocol.write_text("Synthetic portable-operations exercise; no collection authority.\n")
    governance.write_text('{"scope":"synthetic-only","collection_authorized":false}\n')
    bundle = output / "prepared"
    prepared = prepare_human_calibration_study(
        candidates,
        {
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
        },
        {"schema_version": "1.0.0", "artifacts": artifacts},
        artifact_root=media,
        output_directory=bundle,
        study_id="synthetic-portable-operations-v2",
        consent_version="synthetic-consent-v2",
        blinding_key=secrets.token_bytes(32),
        protocol_path=protocol,
        governance_path=governance,
    )
    clock = [1_800_000_000.0]
    operator = secrets.token_urlsafe(32)
    options: dict[str, Any] = {
        "directory": output / "private-store",
        "bundle_directory": bundle,
        "expected_manifest_hash": prepared["manifest_hash"],
        "consent": ConsentDocument(
            "synthetic-consent-v2",
            "Generated example exercise only. No participant research is authorized.",
            session_seconds=60,
            idle_seconds=10,
            invitation_seconds=20,
            withdrawal_seconds=100,
        ),
        "server_key": secrets.token_bytes(32),
        "pseudonym_key": secrets.token_bytes(32),
        "operator_token": operator,
        "clock": lambda: clock[0],
    }
    service = HumanCollectionOperationsV2.create(**options)
    plan = read_json(bundle / "restricted/study-plan.json")
    slots = sorted({str(item["rater_slot"]) for item in plan["assignments"]})
    return SyntheticOperations(
        service,
        options,
        operator,
        [str(uuid.uuid4()) for _ in slots],
        slots,
        plan,
        RESPONSES,
        clock,
    )


def _require(value: bool, step: str) -> None:
    if not value:
        raise RuntimeError("synthetic qualification failed at " + step)


def _denied(operation: Callable[[], Any]) -> bool:
    try:
        operation()
    except PermissionError:
        return True
    return False


def _accept(service: HumanCollectionOperationsV2, invitation: str) -> SessionGrant:
    document = service.consent_document(invitation)
    return service.accept_consent(
        invitation,
        version=document["version"],
        document_hash=document["sha256"],
        accepted=True,
    )


def qualify(output: Path) -> dict[str, Any]:
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    result: dict[str, Any] = {
        "schema_version": "pelicanbench.human-collection-operations-qualification.v2",
        "passed": False,
        "evidence_level": "E2",
        "synthetic_only": True,
        "real_participants": 0,
        "model_calls": 0,
        "network_calls": 0,
        "collection_authorized": False,
        "production_qualified": False,
        "external_copies_erased": False,
        "runtime": {"python": platform.python_version(), "sqlite": sqlite3.sqlite_version},
        "source_hashes": {
            relative: file_hash(ROOT / relative)
            for relative in (
                "src/pelicanbench/human_collection_operations_v2.py",
                "src/pelicanbench/human_collection_v2.py",
                "src/pelicanbench/human_collection_http_v2.py",
                "src/pelicanbench/human_study_exchange.py",
                "scripts/qualify_human_collection_operations_v2.py",
            )
        },
    }
    step = "prepare"
    try:
        exercise = prepare(output / "synthetic")
        service, operator = exercise.service, exercise.operator
        first_invitation = service.invite(
            operator,
            participant_reference=exercise.participants[0],
            rater_slots=[exercise.slots[0]],
        )
        exercise.clock[0] += 21
        step = "expired-invitation-recovery"
        _require(_denied(lambda: service.consent_document(first_invitation)), step)
        replacement = service.reissue_invitation(
            operator, participant_reference=exercise.participants[0]
        )
        first = _accept(service, replacement)
        second = _accept(
            service,
            service.invite(
                operator,
                participant_reference=exercise.participants[1],
                rater_slots=[exercise.slots[1]],
            ),
        )
        for index, grant in enumerate((first, second)):
            for stage, response in exercise.responses.items():
                for item in exercise.plan["assignments"]:
                    if item["rater_slot"] == exercise.slots[index] and stage in item["stages"]:
                        service.submit(grant.session_token, item["assignment_id"], stage, response)
        before = service.export(operator)
        result["synthetic_rows_before_withdrawal"] = len(before["rows"])
        copies = [service.create_managed_copy(operator, kind=kind) for kind in ("export", "backup")]
        step = "persisted-anchor-restart"
        anchor_path = output / "pre-restart-anchor.json"
        with anchor_path.open("x", encoding="utf-8") as destination:
            destination.write(json.dumps(service.operations_checkpoint(operator), sort_keys=True))
        anchor_path.chmod(0o600)
        exercise.clock[0] += 61
        service = HumanCollectionOperationsV2(
            **exercise.options, expected_anchor=read_json(anchor_path)
        )
        _require(_denied(lambda: service.assignments(first.session_token)), step)
        step = "expired-grant-recovery"
        recovered = service.recover_grant(operator, participant_reference=exercise.participants[0])
        _require(recovered.withdrawal_deadline == first.withdrawal_deadline, step)
        _require(recovered.expires_at <= first.withdrawal_deadline, step)
        _require(_denied(lambda: service.withdraw(first.withdrawal_token)), step)
        _require(_denied(lambda: HumanCollectionV2(**exercise.options)), step)
        step = "managed-withdrawal"
        receipt = service.withdraw(recovered.withdrawal_token)
        _require(receipt["external_copies_erased"] is False, step)
        _require(receipt["managed_copy_erasure_complete"] is True, step)
        _require(
            all(not (service.copies_directory / copy["filename"]).exists() for copy in copies),
            step,
        )
        after = service.export(operator)
        _require(
            len(after["rows"]) + receipt["responses_erased"] == len(before["rows"])
            and bool(after["rows"]),
            step,
        )
        status = service.managed_copy_status(operator)
        _require(
            status["managed_erasure_complete"]
            and all(copy["state"] == "erased" for copy in status["copies"]),
            step,
        )
        result.update(
            passed=True,
            checks=[
                "expired-invitation-reissue",
                "persisted-independent-anchor-restart",
                "expired-grant-rotation",
                "original-withdrawal-deadline-preserved",
                "old-grants-revoked",
                "legacy-service-reopen-rejected",
                "managed-export-and-backup-erased",
                "other-participant-active-rows-preserved",
            ],
            managed_copies_erased=len(status["copies"]),
            synthetic_rows_after_withdrawal=len(after["rows"]),
            final_checkpoint_sha256=content_hash(
                json.dumps(service.operations_checkpoint(operator), sort_keys=True).encode()
            ),
        )
    except Exception as error:
        result["failure"] = {"step": step, "type": type(error).__name__}
    with (output / "qualification.json").open("x", encoding="utf-8") as destination:
        destination.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    result = qualify(arguments.output)
    print(json.dumps({"passed": result["passed"], "synthetic_only": True}, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
