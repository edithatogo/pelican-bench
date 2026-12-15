#!/usr/bin/env python3
"""Exercise the local V2 study service with generated synthetic identities and images."""

from __future__ import annotations

import argparse
import json
import platform
import secrets
import sqlite3
import uuid
from pathlib import Path
from typing import Any

from PIL import Image

from pelicanbench.human_collection_v2 import ConsentDocument, HumanCollectionV2, SessionGrant
from pelicanbench.human_study_exchange import prepare_human_calibration_study
from pelicanbench.io import content_hash, file_hash, read_json, write_json

ROOT = Path(__file__).resolve().parents[1]
RESPONSES: dict[str, dict[str, Any]] = {
    "blind-recognition": {
        "animal_open_text": "synthetic bird",
        "mobile_object_open_text": "synthetic bicycle",
        "relation_open_text": "synthetic riding relation",
        "recognition_confidence": 80,
    },
    "prompt-aware-criteria": {
        "animal_defects": "synthetic fixture response",
        "object_defects": "synthetic fixture response",
        "interaction_defects": "synthetic fixture response",
        "animal_rating_1_to_5": 4,
        "object_rating_1_to_5": 4,
        "interaction_rating_1_to_5": 4,
        "criterion_confidence": 80,
    },
    "pairwise-preference": {"pairwise_winner": "tie"},
}


def qualify(output: Path) -> dict[str, Any]:
    """Run real storage transactions; generated ratings are never human observations."""
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    result: dict[str, Any] = {
        "schema_version": "pelicanbench.human-collection-qualification.v2",
        "passed": False,
        "evidence_level": "E2",
        "synthetic_only": True,
        "real_participants": 0,
        "model_calls": 0,
        "collection_authorized": False,
        "production_qualified": False,
        "empirical_release_claim_permitted": False,
        "runtime": {"python": platform.python_version(), "sqlite": sqlite3.sqlite_version},
    }
    try:
        media_root = output / "images"
        media_root.mkdir()
        candidates: list[dict[str, Any]] = []
        artifacts: list[dict[str, Any]] = []
        for index in range(2):
            path = media_root / f"synthetic-{index}.png"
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
                    "prompt": "Synthetic private prompt; this is not an evaluation output.",
                }
            )
        protocol, governance = (
            output / "synthetic-protocol.txt",
            output / "synthetic-governance.json",
        )
        protocol.write_text("Synthetic fixture exercise only; no participant-study authority.\n")
        write_json(governance, {"scope": "synthetic-only", "collection_authorized": False})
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
            artifact_root=media_root,
            output_directory=bundle,
            study_id="synthetic-local-service-v2",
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
                "Synthetic consent transaction; no real participants.",
                session_seconds=60,
                idle_seconds=10,
                withdrawal_seconds=100,
            ),
            "server_key": secrets.token_bytes(32),
            "pseudonym_key": secrets.token_bytes(32),
            "operator_token": operator,
            "clock": lambda: clock[0],
        }
        service = HumanCollectionV2.create(**options)
        plan = read_json(bundle / "restricted/study-plan.json")
        slots = sorted({item["rater_slot"] for item in plan["assignments"]})
        grants: list[SessionGrant] = []
        for slot in slots:
            invitation = service.invite(
                operator, participant_reference=str(uuid.uuid4()), rater_slots=[slot]
            )
            try:
                service.assignments(invitation)
                raise AssertionError("invitation bypassed the consent/session boundary")
            except PermissionError:
                pass
            document = service.consent_document(invitation)
            grants.append(
                service.accept_consent(
                    invitation,
                    version=document["version"],
                    document_hash=document["sha256"],
                    accepted=True,
                )
            )
        for slot, grant in zip(slots, grants, strict=True):
            for stage, response in RESPONSES.items():
                for item in plan["assignments"]:
                    if item["rater_slot"] == slot and stage in item["stages"]:
                        service.view(grant.session_token, item["assignment_id"])
                        service.submit(grant.session_token, item["assignment_id"], stage, response)
        exported = service.export(operator)
        if not exported["validation"]["complete"]:
            raise AssertionError("synthetic return did not validate completely")
        reopened = HumanCollectionV2(**options)
        if reopened.export(operator) != exported:
            raise AssertionError("restart changed durable responses")
        before = reopened.audit(operator)
        clock[0] += 61
        try:
            reopened.assignments(grants[0].session_token)
            raise AssertionError("expired session was accepted")
        except PermissionError:
            pass
        erased = reopened.withdraw(grants[0].withdrawal_token)
        if reopened.withdraw(grants[0].withdrawal_token) != erased:
            raise AssertionError("withdrawal retry changed its receipt")
        remaining = reopened.export(operator)
        if len(remaining["rows"]) + erased["responses_erased"] != len(exported["rows"]):
            raise AssertionError("withdrawal lost or retained the wrong owner's rows")
        result.update(
            passed=True,
            checks=[
                "invitation-is-not-a-session",
                "exact-document-consent-transaction",
                "server-side-staged-views",
                "canonical-return-validator-complete",
                "durable-restart",
                "absolute-session-expiry",
                "independent-withdrawal-capability",
                "owner-scoped-payload-erasure",
                "idempotent-withdrawal",
                "authenticated-audit-chain",
            ],
            prepared_counts=prepared["counts"],
            synthetic_records_before_withdrawal=len(exported["rows"]),
            synthetic_records_after_withdrawal=len(remaining["rows"]),
            withdrawal=erased,
            audit_before=before,
            audit_after=reopened.audit(operator),
            manifest_hash=prepared["manifest_hash"],
            returned_rows_hash=content_hash(exported["rows"]),
        )
    except Exception as error:
        result.update(error_type=type(error).__name__, error=str(error)[:1000])
    result["source_files"] = [
        {"path": relative, "sha256": file_hash(ROOT / relative)}
        for relative in (
            "src/pelicanbench/human_collection_v2.py",
            "src/pelicanbench/human_study.py",
            "src/pelicanbench/human_study_exchange.py",
            "scripts/qualify_human_collection_v2.py",
        )
    ]
    result["limitations"] = [
        "Capability possession does not prove human identity or consent comprehension.",
        "Permitted free text remains potentially identifying; field validation is not deidentification.",
        "Withdrawal erases local active payloads, not external exports, backups or physical snapshots.",
        "Identity delivery, participant UI, HTTP/TLS/CSRF, private hosted storage "
        "and operational governance remain unqualified.",
        "Synthetic responses are not participant observations or empirical calibration.",
    ]
    write_json(output / "qualification.json", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    result = qualify(arguments.output)
    print(json.dumps({"passed": result["passed"], "synthetic_only": True}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
