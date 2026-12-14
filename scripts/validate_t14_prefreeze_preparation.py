#!/usr/bin/env python3
"""Validate T14 prefreeze locks without creating a freeze or custody artifact."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADVISORY = ROOT / "benchmark/evidence/advisory/t14"


def require(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    blinding = json.loads((ADVISORY / "blinding-duplicate-plan.json").read_text())
    renderer = json.loads((ADVISORY / "renderer-toolchain-lock.json").read_text())
    candidate = ROOT / "benchmark/fixtures/repair/candidate/manifest.json"
    require(blinding["status"] == "prefreeze-protocol-only", "blinding plan status drift")
    require(
        blinding["candidate_manifest_sha256"] == digest(candidate),
        "blinding candidate binding drift",
    )
    require(blinding["alias_rule"]["study_specific_secret_required"] is True, "secret gate lost")
    require(blinding["alias_rule"]["secret_must_not_be_committed"] is True, "secret policy lost")
    require(blinding["duplicate_rule"]["duplicate_assignment_count"] == 10, "duplicate count drift")
    require(
        blinding["duplicate_rule"]["interpretation"] == "repeated-measure-not-independent-episode",
        "duplicate interpretation drift",
    )
    custody = blinding["custody_gate"]
    require(
        custody["status"] == "procedural-self-custody-bound-not-independent",
        "custody gate drift",
    )
    require(custody["custodian_id"] == "benchmark-steward", "custodian drift")
    require(custody["independence_claimed"] is False, "custody independence overclaim")
    require(custody["alias_manifest_present"] is True, "alias custody state drift")
    require(custody["duplicate_schedule_present"] is True, "duplicate custody state drift")
    require(
        all(
            custody[field] is False
            for field in (
                "freeze_effect",
                "ratings_authorized",
                "unblinding_authorized",
            )
        ),
        "prefreeze plan overclaims authority",
    )
    require(renderer["status"] == "observed-local-prefreeze-lock", "renderer status drift")
    packet = json.loads((ADVISORY / "pending-freeze-decision.json").read_text())
    require(
        digest(ADVISORY / "renderer-toolchain-lock.json")
        == packet["renderer_toolchain_lock_sha256"],
        "historical renderer freeze binding drift",
    )
    current = json.loads((ROOT / "benchmark/toolchains/renderer-current.json").read_text())
    require(
        set(current["inputs"]) == {"src/pelicanbench/render.py", "pyproject.toml", "uv.lock"}
        and all(
            current["inputs"][relative] == digest(ROOT / relative) for relative in current["inputs"]
        ),
        "toolchain lock binding drift",
    )
    require(current["passed"] is True, "current toolchain conformance failed")
    require(current["status"] == "public-fixture-conformance", "toolchain status drift")
    require(current["evidence_level"] == "E2", "toolchain evidence overclaim")
    reference_path = ROOT / "benchmark/toolchains/renderer-reference-main-2e215c6.json"
    reference = json.loads(reference_path.read_text())
    require(
        current["reference_sha256"] == digest(reference_path)
        and current["reference_commit"] == reference["repository_commit"],
        "toolchain reference drift",
    )
    require(
        len(current["cases"]) == len(reference["cases"]) == 2,
        "toolchain public fixture conformance missing",
    )
    for case, expected in zip(current["cases"], reference["cases"], strict=True):
        require(
            all(case[key] == expected[key] for key in ("path", "source_sha256", "render_hash"))
            and digest(ROOT / expected["path"]) == expected["source_sha256"]
            and case["observed_render_hash"] == expected["render_hash"]
            and case["passed"] is True,
            "toolchain public fixture evidence drift",
        )
    bridge = current["renderer_bridge"]
    require(
        bridge["materially_different"] is False
        and bridge["canonical_hash"] == reference["cases"][0]["render_hash"]
        and 0 <= bridge["mean_absolute_error"] <= 0.02
        and 0 <= bridge["differing_pixel_fraction"] <= 0.02,
        "toolchain renderer bridge conformance failed",
    )
    require(
        set(current["authority_effect"])
        == {
            "historical_freeze",
            "human_ratings",
            "empirical_promotion",
            "publication",
            "independent_reproduction",
        }
        and all(value is False for value in current["authority_effect"].values()),
        "toolchain authority overclaim",
    )
    require(
        not any(renderer["boundaries"].values()),
        "local toolchain observation overclaims an external gate",
    )
    print("Historical T14 freeze verified; current toolchain has separate E2 fixture conformance")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
