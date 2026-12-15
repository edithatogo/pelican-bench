#!/usr/bin/env python3
"""Fit the explicitly unpromoted T09 candidate from bounded, prepared observations."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from pelicanbench.crossed_candidate import (
    CANDIDATE_VERSION,
    CrossedObservation,
    CrossedSpecification,
    fit_crossed_candidate,
)
from pelicanbench.io import content_hash, file_hash


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--specification", type=Path, required=True)
    parser.add_argument(
        "--observations", type=Path, required=True, help="JSON array; one outcome per row"
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="new candidate-only JSON receipt"
    )
    arguments = parser.parse_args()
    if arguments.output.exists():
        parser.error("output must be new; previous candidate evidence is retained")
    input_hashes: dict[str, str] = {}
    report: dict[str, Any]
    try:
        inputs = {}
        for name, path in (
            ("specification", arguments.specification),
            ("observations", arguments.observations),
        ):
            with path.open("rb") as handle:
                payload = handle.read(8 * 1024 * 1024 + 1)
            if not 0 < len(payload) <= 8 * 1024 * 1024:
                raise ValueError("candidate input exceeds the 8 MiB file bound")
            inputs[name] = payload
            input_hashes[name] = content_hash(payload)
        specification = CrossedSpecification.model_validate_json(inputs["specification"])
        observations = json.loads(inputs["observations"])
        if not isinstance(observations, list):
            raise ValueError("observations must be a JSON array")
        report = fit_crossed_candidate(
            (CrossedObservation.model_validate(row) for row in observations),
            specification=specification,
        )
    except (OSError, ValueError, TypeError) as error:
        report = {
            "candidate_version": CANDIDATE_VERSION,
            "status": "rejected",
            "error_type": type(error).__name__,
            "reason": str(error).splitlines()[0][:200],
            "evidence_level": "E2",
            "confirmatory_eligible": False,
            "empirical_release_claim_permitted": False,
        }
    report["source_hashes"] = {
        "entry_script": file_hash(__file__),
        "candidate_module": file_hash(
            Path(__file__).resolve().parents[1] / "src/pelicanbench/crossed_candidate.py"
        ),
    }
    report["input_file_hashes"] = input_hashes
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    with arguments.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(json.dumps({"status": report["status"], "confirmatory_eligible": False}))
    return int(report["status"] != "candidate-fit")


if __name__ == "__main__":
    raise SystemExit(main())
