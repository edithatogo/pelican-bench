#!/usr/bin/env python3
"""Reconcile admitted T24 metadata offline; never admit text or human evidence."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from pelicanbench.io import file_hash, read_json, read_jsonl, write_json
from pelicanbench.source_rights import audit_sourced_artifacts

TRACK = "conductor/tracks/t24-commentary-permission-and-empirical-acceptance"
RECEIPT = f"{TRACK}/acceptance-preparation.json"
REGISTRY = "data/sources/source-registry.json"
LEDGER = "data/sources/rights-ledger.json"
ARCHIVE_METADATA = "data/derived/simon-archive-metadata-2026-12-15.jsonl"
FEED_METADATA = "data/derived/simon-feed-metadata-2026-12-15.jsonl"
ARCHIVE_AUDIT = "data/sources/simon-archive-2026-12-15.json"
OPERATIONS = "benchmark/evidence/snapshots/simon-corpus-operations.json"
SOURCE_ID = "simon-tag-archive"
INPUTS = (
    REGISTRY,
    LEDGER,
    ARCHIVE_METADATA,
    FEED_METADATA,
    ARCHIVE_AUDIT,
    OPERATIONS,
    "data/derived/simon-feed-metadata-2026-12-15.summary.json",
    "data/sources/operations-policy.json",
    "data/fixtures/corpus.jsonl",
    "data/derived/castillo-2026-prompt-corpus.jsonl",
    "docs/simon-corpus-method.md",
    "docs/simon-corpus-incident-runbook.md",
    f"{TRACK}/inherited-corpus-method.md",
    f"{TRACK}/spec.md",
    f"{TRACK}/metadata.json",
    f"{TRACK}/acceptance-preparation.md",
    "src/pelicanbench/corpus.py",
    "src/pelicanbench/corpus_cli.py",
    "scripts/prepare_t24_acceptance.py",
)


def _inventory(root: Path, relative: str) -> dict[str, Any]:
    by_url: dict[str, Any] = {}
    record_ids: set[str] = set()
    for row in read_jsonl(root / relative):
        url, record_id = row.get("url"), row.get("record_id")
        if (
            row.get("source_id") != SOURCE_ID
            or not isinstance(url, str)
            or not url
            or not isinstance(record_id, str)
            or not record_id
            or row.get("content_text") is not None
        ):
            raise ValueError("expected admitted Simon bibliographic metadata only")
        if url in by_url or record_id in record_ids:
            raise ValueError("duplicate URL or record identity in metadata inventory")
        by_url[url] = row
        record_ids.add(record_id)
    return by_url


def build_packet(root: Path) -> dict[str, Any]:
    """Describe this metadata-only baseline; changed permission needs a new review."""
    audit = audit_sourced_artifacts(root)
    if not audit.passed:
        raise ValueError("rights audit failed; no T24 preparation receipt written")
    sources = [
        item for item in read_json(root / REGISTRY)["sources"] if item["source_id"] == SOURCE_ID
    ]
    decisions = [
        item for item in read_json(root / LEDGER)["decisions"] if item["source_id"] == SOURCE_ID
    ]
    if (
        len(sources) != 1
        or len(decisions) != 1
        or sources[0]["rights_status"] != "metadata-only"
        or set(sources[0]["permitted_uses"]) != {"link", "bibliographic metadata"}
        or decisions[0]["decision"] != "link-only-until-review"
    ):
        raise ValueError("metadata-only preparation scope changed; obtain a new rights review")
    archive = _inventory(root, ARCHIVE_METADATA)
    feed = _inventory(root, FEED_METADATA)
    capture = read_json(root / ARCHIVE_AUDIT)
    archive_urls, feed_urls = set(archive), set(feed)
    if (
        archive_urls != set(capture["archive_urls"])
        or len(archive) != capture["archive_posts"]
        or len(feed) != capture["feed_posts"]
        or sorted(archive_urls - feed_urls) != capture["missing_from_feed"]
        or sorted(feed_urls - archive_urls) != capture["missing_from_archive"]
    ):
        raise ValueError("metadata inventory disagrees with the retained archive audit")
    ownership = read_json(root / OPERATIONS)["ownership"]
    return {
        "schema_version": "t24-acceptance-preparation-v1",
        "track_id": "T24",
        "scope": "Existing admitted metadata only; no acquisition or annotation execution",
        "empirical_acceptance": "blocked",
        "source_bindings": [
            {"path": relative, "sha256": file_hash(root / relative)} for relative in INPUTS
        ],
        "inventory": {
            "archive_records": len(archive),
            "feed_records": len(feed),
            "unique_post_urls": len(archive_urls | feed_urls),
            "exact_url_associations": len(archive_urls & feed_urls),
            "archive_without_feed": len(archive_urls - feed_urls),
            "feed_outside_archive": len(feed_urls - archive_urls),
            "retained_commentary_documents": 0,
            "eligible_commentary_documents": 0,
        },
        "url_associations": [
            {
                "url": url,
                "archive_record_id": archive[url]["record_id"],
                "feed_record_id": feed[url]["record_id"],
                "feed_content_sha256": feed[url].get("content_sha256"),
                "text_revision_equivalence": "unestablished",
            }
            for url in sorted(archive_urls & feed_urls)
        ],
        "held_source": {
            "source_id": SOURCE_ID,
            "applies_to": [ARCHIVE_METADATA, FEED_METADATA],
            "rights_status": sources[0]["rights_status"],
            "rights_decision": decisions[0]["decision"],
            "reasons": [
                "No accepted permission for raw and derived commentary is recorded for this source.",
                "No full commentary documents are retained in these admitted inventories.",
                "No human annotation, adjudication or normative-review receipts were supplied.",
            ],
        },
        "corpus_ownership_record": ownership,
        "ownership_limit": "A general source-operations role is not a corpus appointment receipt.",
        "study": {
            "required_documents": 100,
            "required_annotators_per_document": 2,
            "stratification": ["time", "model family", "post length", "commentary type"],
            "selected_documents": [],
            "human_annotation_receipts_supplied": 0,
            "split_and_stratum_assignments": "pending permitted documents and protocol review",
            "held_out_metrics": None,
            "human_reviewed_normative_mappings": None,
        },
        "excluded_engineering_evidence": {
            "synthetic_fixture_documents": len(read_jsonl(root / "data/fixtures/corpus.jsonl")),
            "project_original_prompt_records": len(
                read_jsonl(root / "data/derived/castillo-2026-prompt-corpus.jsonl")
            ),
            "contribution_to_required_commentary_documents": 0,
        },
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    action.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    packet = build_packet(args.root)
    if args.check:
        if packet != read_json(args.root / RECEIPT):
            raise ValueError("T24 preparation receipt is stale; review changed source bindings")
    else:
        write_json(args.output, packet)
    print("T24_PREPARATION_OK; empirical acceptance remains blocked")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
