#!/usr/bin/env python3
"""Compare a new tagged-source rehearsal with an immutable reviewed receipt.

Matching source bytes establishes technical reproduction only. This command
does not appoint a steward or certify recovery of a published release package.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

IDENTITY_FIELDS = (
    "schema_version",
    "status",
    "evidence_level",
    "tag",
    "tag_object",
    "commit",
    "tree",
    "archive_sha256",
    "script_sha256",
    "files",
    "validation",
    "independent_operator",
    "published_release_package_recovered",
)
MAX_RECEIPT_BYTES = 1024 * 1024


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, child in pairs:
        if key in value:
            raise ValueError(f"duplicate receipt member: {key}")
        value[key] = child
    return value


def _payload(path: Path) -> bytes:
    with path.open("rb") as handle:
        payload = handle.read(MAX_RECEIPT_BYTES + 1)
    if len(payload) > MAX_RECEIPT_BYTES:
        raise ValueError("recovery receipt exceeds byte bound")
    return payload


def _decode(payload: bytes) -> dict[str, Any]:
    value = json.loads(payload, object_pairs_hook=_unique_object)
    if not isinstance(value, dict):
        raise ValueError("recovery receipt must be an object")
    # Reject non-finite JSON extensions before comparing or writing evidence.
    json.dumps(value, allow_nan=False)
    return value


def read_receipt(path: Path) -> dict[str, Any]:
    return _decode(_payload(path))


def compare_receipts(reference: dict[str, Any], observed: dict[str, Any]) -> dict[str, Any]:
    expected_claims = {
        "schema_version": "contract-source-recovery-v1",
        "status": "source-archive-fixture-verified",
        "evidence_level": "E2",
        "independent_operator": False,
        "published_release_package_recovered": False,
    }
    for field, expected in expected_claims.items():
        if field not in reference or json.dumps(reference[field]) != json.dumps(expected):
            raise ValueError(f"reference receipt has an unsupported {field}")
    for field in IDENTITY_FIELDS:
        if field not in reference or field not in observed:
            raise ValueError(f"receipt is missing {field}")
        # JSON comparison also distinguishes false from 0 and true from 1.
        if json.dumps(reference[field], sort_keys=True, allow_nan=False) != json.dumps(
            observed[field], sort_keys=True, allow_nan=False
        ):
            raise ValueError(f"recovered receipt differs from reviewed {field}")
    for receipt in (reference, observed):
        if set(receipt) != {*IDENTITY_FIELDS, "environment", "limitations"}:
            raise ValueError("recovery receipt has unexpected or missing fields")
        if not isinstance(receipt["environment"], dict) or not receipt["environment"]:
            raise ValueError("recovery receipt needs an environment record")
    if not reference["files"] or not reference["validation"].get("fixtures"):
        raise ValueError("empty files or fixtures cannot establish recovery")
    return {
        "schema_version": "contract-source-recovery-comparison-v1",
        "status": "tagged-source-recovery-matches-reference",
        "evidence_level": "E2",
        "tag": observed["tag"],
        "commit": observed["commit"],
        "archive_sha256": observed["archive_sha256"],
        "identity_fields_compared": list(IDENTITY_FIELDS),
        "files_verified": len(observed["files"]),
        "schemas_validated": observed["validation"]["schemas_validated"],
        "records_accepted": sum(row["accepted"] for row in observed["validation"]["fixtures"]),
        "malformed_records_rejected": sum(
            row["rejected"] for row in observed["validation"]["fixtures"]
        ),
        "reference_environment": reference["environment"],
        "observed_environment": observed["environment"],
        "independent_human_acceptance": False,
        "published_release_package_recovered": False,
        "limitations": [
            "Reproduces the existing tagged-source rehearsal, not a prior published package.",
            "A hosted run does not appoint a backup steward or supply a human recovery witness.",
            "No operational acceptance, release promotion or normative content change.",
        ],
    }


def verify(reference_path: Path, observed_path: Path, reference_sha256: str) -> dict[str, Any]:
    if re.fullmatch(r"[0-9a-f]{64}", reference_sha256) is None:
        raise ValueError("reference receipt hash must be an exact SHA-256 digest")
    reference_bytes = _payload(reference_path)
    observed_bytes = _payload(observed_path)
    if hashlib.sha256(reference_bytes).hexdigest() != reference_sha256:
        raise ValueError("reference receipt hash differs from the reviewed baseline")
    result = compare_receipts(_decode(reference_bytes), _decode(observed_bytes))
    result["reference_receipt_sha256"] = reference_sha256
    result["observed_receipt_sha256"] = hashlib.sha256(observed_bytes).hexdigest()
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--reference-sha256", required=True)
    parser.add_argument("--observed", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = verify(args.reference, args.observed, args.reference_sha256)
    result["execution_context"] = {
        name: os.environ.get(name)
        for name in (
            "GITHUB_REPOSITORY",
            "GITHUB_SHA",
            "GITHUB_RUN_ID",
            "GITHUB_RUN_ATTEMPT",
            "GITHUB_WORKFLOW_REF",
            "RUNNER_OS",
        )
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
