#!/usr/bin/env python3
"""Verify and measure an admission-pending, licensed historical SVG inventory offline."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any, cast

from pelicanbench.image_analysis import analyse_svg
from pelicanbench.io import content_hash, file_hash, read_json, write_json
from pelicanbench.longitudinal import timeline_summary
from pelicanbench.models import HistoricalObservation
from pelicanbench.qualification_readiness import observe_qualification_environment
from pelicanbench.source_rights import audit_sourced_artifacts

SOURCE_ID = "bbinwang-pelican-bicycle"
SOURCE_REPOSITORY = "https://github.com/bbinwang/pelican-bicycle"


def _verified_file(bundle: Path, item: dict[str, Any]) -> bytes:
    name = item.get("local_path")
    if not isinstance(name, str) or Path(name).name != name or name in {"", ".", ".."}:
        raise ValueError("historical artifact paths must be confined filenames")
    path = bundle / name
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 1_000_000:
        raise ValueError("historical artifact must be a bounded regular file")
    payload = path.read_bytes()
    blob = hashlib.sha1(
        b"blob " + str(len(payload)).encode() + b"\0" + payload, usedforsecurity=False
    ).hexdigest()
    if (
        type(item.get("byte_length")) is not int
        or len(payload) != item["byte_length"]
        or content_hash(payload) != item.get("sha256")
        or blob != item.get("upstream_git_blob")
    ):
        raise ValueError("historical artifact bytes differ from the licensed inventory")
    revision = item.get("upstream_revision")
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("historical source revision must be immutable")
    if item.get("url") != f"{SOURCE_REPOSITORY}/blob/{revision}/{item.get('upstream_path')}":
        raise ValueError("historical artifact source URL does not bind its revision")
    return payload


def analyse_licensed_history(root: Path) -> dict[str, Any]:
    """Retain every declared artifact, including static-profile failures.

    The inventory documents the publisher's license and attribution. Verification
    establishes byte identity, not legal adjudication or model-execution provenance.
    """
    bundle = root / "data/candidates/licensed-history"
    for part in (root / "data", root / "data/candidates", bundle):
        if part.is_symlink():
            raise ValueError("historical source directories cannot contain symlinks")
    manifest_path = bundle / "manifest.json"
    if manifest_path.is_symlink() or not 0 < manifest_path.stat().st_size <= 1_000_000:
        raise ValueError("historical inventory must be a bounded regular file")
    manifest = read_json(manifest_path)
    if not audit_sourced_artifacts(root).passed:
        raise ValueError("historical byte artifacts require a recorded redistribution decision")
    if manifest.get("retention_status") == "metadata-only":
        raise ValueError(
            "historical inventory is metadata-only; source admission and retained bytes "
            "are required before a new analysis"
        )
    if (
        manifest.get("schema_version") != "1.0.0"
        or manifest.get("source_id") != SOURCE_ID
        or manifest.get("license") != "MIT"
    ):
        raise ValueError("unsupported historical source inventory")
    if (
        manifest.get("admission_status") != "pending-independent-review"
        or manifest.get("release_eligible") is not False
    ):
        raise ValueError("candidate inventory cannot promote its own admission status")
    raw_entries = manifest.get("files")
    if not isinstance(raw_entries, list):
        raise ValueError("historical inventory must contain a bounded file list")
    entry_items = cast(list[object], raw_entries)
    if not 2 <= len(entry_items) <= 100:
        raise ValueError("historical inventory must contain a bounded file list")
    entries: list[dict[str, Any]] = []
    retained: dict[str, bytes] = {}
    for raw_item in entry_items:
        if not isinstance(raw_item, dict):
            raise ValueError("historical inventory entries must be objects")
        item = cast(dict[str, Any], raw_item)
        entries.append(item)
        if item.get("local_path") is None and item.get("upstream_path") == "README.md":
            continue
        name = item.get("local_path")
        if not isinstance(name, str) or name in retained:
            raise ValueError("historical inventory has duplicate or missing file paths")
        retained[name] = _verified_file(bundle, item)
    if "LICENSE" not in retained:
        raise ValueError("the source copyright and permission notice must accompany the artifacts")
    if {path.name for path in bundle.iterdir()} != set(retained) | {"manifest.json"}:
        raise ValueError("historical bundle contains an undeclared file")
    observations: list[HistoricalObservation] = []
    outcomes: list[dict[str, Any]] = []
    acceptance_rows: list[dict[str, Any]] = []
    for item in entries:
        name = item.get("local_path")
        if not isinstance(name, str) or not name.endswith(".svg"):
            continue
        if not isinstance(item.get("publication_commit_time"), str):
            raise ValueError(
                "historical artifacts require an explicitly attributed publication date"
            )
        features = analyse_svg(retained[name].decode("utf-8"))
        annotations = {
            key: features[key]
            for key in (
                "element_count",
                "attribute_count",
                "path_characters",
                "visible_shape_count",
            )
            if key in features
        }
        annotations.update(
            date_basis="upstream Git committer timestamp, not generation time",
            model_attribution="publisher-declared; immutable model revision unavailable",
            static_profile_valid=features["valid"],
            render_nonblank=features.get("render", {}).get("nonblank"),
        )
        observations.append(
            HistoricalObservation(
                observation_id=f"{SOURCE_ID}:{name}",
                source_id=SOURCE_ID,
                observed_at=item["publication_commit_time"],
                model_id=Path(name).stem,
                artifact_url=item["url"],
                artifact_hash=item["sha256"],
                rights_status="licensed",
                annotations=annotations,
            )
        )
        outcomes.append({"artifact": name, "features": features})
        # The admitted inventory supplies publication metadata, not original run
        # receipts or calibrated labels. A future evidence intake needs review;
        # newly asserted metadata cannot authenticate these historical executions.
        exclusions = [
            "generation-execution-provenance-not-supplied",
            "calibrated-semantic-annotations-not-supplied",
            "temporal-comparison-not-validated",
        ]
        render_hash = features["render"].get("render_hash")
        if not features["valid"]:
            exclusions.append("static-profile-rejected")
        elif render_hash is None:
            exclusions.append("canonical-render-unavailable")
        acceptance_rows.append(
            {
                "artifact": name,
                "artifact_sha256": item["sha256"],
                "upstream_revision": item["upstream_revision"],
                "upstream_path": item["upstream_path"],
                "publication_commit_time": item["publication_commit_time"],
                "publisher_model_label": Path(name).stem,
                "generation_provenance": {
                    "generated_at": None,
                    "generation_time_interval": None,
                    "model_revision": None,
                    "prompt": None,
                    "configuration": None,
                    "execution_receipt": None,
                },
                "render_hash": render_hash,
                "calibrated_semantics": {
                    "assessment": None,
                    "calibration_receipt": None,
                    "estimate": None,
                    "uncertainty_interval": None,
                },
                "temporal_eligible": False,
                "exclusions": exclusions,
            }
        )
    if not observations:
        raise ValueError("historical inventory contains no SVG observations")
    report = {
        "schema_version": "1.0.0",
        "source_id": SOURCE_ID,
        "inventory_sha256": file_hash(manifest_path),
        "rights_ledger_sha256": file_hash(root / "data/sources/rights-ledger.json"),
        "artifact_count": len(observations),
        "admission_status": "pending-independent-review",
        "release_eligible": False,
        "static_profile_accepted": sum(outcome["features"]["valid"] for outcome in outcomes),
        "timeline": timeline_summary(observations),
        "observations": [item.model_dump(mode="json") for item in observations],
        "outcomes": outcomes,
        "acceptance": {
            "status": "blocked-missing-authentic-evidence",
            "evidence_scope": "admitted inventory and retained source evidence only",
            "date_basis": "upstream Git committer timestamp, not generation time",
            "artifacts": acceptance_rows,
            "eligible_temporal_observations": 0,
            "excluded_temporal_observations": len(acceptance_rows),
            "temporal_estimate": None,
            "temporal_interval": None,
            "uncertainty_basis": "not identifiable; no authenticated times or calibrated outcomes",
            "independent_operations_receipt": None,
        },
        "runtime": observe_qualification_environment(root),
        "evidence_level": "E2",
        "empirical_release_claim_permitted": False,
        "limitations": [
            "byte redistribution clearance does not establish empirical admission or model-execution provenance",
            "publication timestamps do not establish model generation times",
            "publisher model labels are not independently authenticated execution receipts",
            "one convenience archive with differing models and settings does not estimate causal progress or reliability",
            "source diagnostics and canonical renders are not calibrated anatomy, mechanics or interaction scores",
            "static-profile rejections remain in the artifact inventory; animated inputs are not rendered",
        ],
    }
    return report | {"report_hash": content_hash(report)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        raise ValueError("retain historical reports; choose a new output path")
    report = analyse_licensed_history(args.root)
    if args.output is None:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        write_json(args.output, report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
