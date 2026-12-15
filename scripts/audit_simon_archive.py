#!/usr/bin/env python3
"""Acquire a bounded metadata-only Simon archive/feed comparison without post export."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pelicanbench.io import content_hash, write_json, write_jsonl
from pelicanbench.simon_archive import ARCHIVE_URL, compare_archive_feed, parse_simon_archive_page
from pelicanbench.simon_corpus import (
    DEFAULT_SIMON_ATOM_URL,
    fetch_atom,
    parse_simon_atom,
    write_simon_atom_corpus,
)


def acquire_archive(output: Path) -> dict[str, Any]:
    if output.exists():
        raise ValueError("retain archive snapshots; choose a new output directory")
    started = datetime.now(UTC).isoformat()
    first_payload = fetch_atom(ARCHIVE_URL)
    first = parse_simon_archive_page(first_payload)
    pages = [first]
    total_bytes = len(first_payload)
    for number in range(2, first.page_count + 1):
        payload = fetch_atom(f"{ARCHIVE_URL}?page={number}")
        total_bytes += len(payload)
        if total_bytes > 20_000_000:
            raise ValueError("archive acquisition exceeds its total byte budget")
        pages.append(parse_simon_archive_page(payload, page_number=number))
    feed_payload = fetch_atom(DEFAULT_SIMON_ATOM_URL)
    corpus = parse_simon_atom(feed_payload)
    if parse_simon_archive_page(fetch_atom(ARCHIVE_URL)) != first:
        raise ValueError("first archive page changed during acquisition; retry a new snapshot")
    report = compare_archive_feed(pages, corpus)
    report.update(
        retrieval_started_at=started,
        retrieval_finished_at=datetime.now(UTC).isoformat(),
        feed_payload_sha256=content_hash(feed_payload),
        feed_payload_bytes=len(feed_payload),
        first_page_rechecked=True,
    )
    report.pop("report_hash")
    report["report_hash"] = content_hash(report)
    output.mkdir(parents=True)
    write_json(output / "coverage.json", report)
    write_simon_atom_corpus(corpus, output / "feed-metadata.jsonl")
    write_jsonl(
        output / "archive-metadata.jsonl",
        [
            {
                "source_id": "simon-tag-archive",
                "entry_id": url,
                "url": url,
                "record_id": "archive:" + content_hash(url).split(":", 1)[1][:20],
                "rights_status": "metadata-only",
            }
            for url in report["archive_urls"]
        ],
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    result = acquire_archive(parser.parse_args().output)
    print(
        f"Archive: {result['archive_posts']} posts; feed: {result['feed_posts']}; complete index: {result['archive_complete']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
