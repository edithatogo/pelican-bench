"""Bounded bibliographic coverage of the Simon tag archive against its Atom feed.

Archive HTML is inspected in memory for bookmark URLs and pagination only. Reports
retain fixity and bibliographic URLs, never source commentary, images or SVG bytes.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from itertools import islice
from typing import Any
from urllib.parse import urljoin, urlsplit, urlunsplit

from .io import content_hash
from .simon_corpus import SimonAtomCorpus, SimonCorpusPolicy, deduplicate_entries

ARCHIVE_URL = "https://simonwillison.net/tags/pelican-riding-a-bicycle/"
MAX_ARCHIVE_PAGES = 50


def _entry_url(value: str) -> str:
    parsed = urlsplit(urljoin(ARCHIVE_URL, value))
    if (
        parsed.scheme not in {"http", "https"}
        or parsed.netloc != "simonwillison.net"
        or parsed.query
        or not re.fullmatch(r"/\d{4}/[A-Za-z]{3}/\d{1,2}/[^/]+/", parsed.path)
    ):
        raise ValueError("archive entry must be a canonical Simon post URL")
    return urlunsplit(("https", parsed.netloc, parsed.path, "", ""))


class _ArchiveParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.urls: list[str] = []
        self.totals: list[int] = []
        self.pagination: list[tuple[int, int]] = []
        self.heading = False
        self.current = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "h2":
            self.heading = True
        if tag == "span" and "current" in (values.get("class") or "").split():
            self.current = True
        if tag == "a" and "bookmark" in (values.get("rel") or "").split():
            self.urls.append(_entry_url(values.get("href") or ""))

    def handle_endtag(self, tag: str) -> None:
        if tag == "h2":
            self.heading = False
        if tag == "span":
            self.current = False

    def handle_data(self, data: str) -> None:
        if self.heading and (match := re.search(r"\b(\d+) posts tagged", data)):
            self.totals.append(int(match.group(1)))
        if self.current and (match := re.fullmatch(r"\s*page\s+(\d+)\s*/\s*(\d+)\s*", data)):
            self.pagination.append((int(match.group(1)), int(match.group(2))))


@dataclass(frozen=True, slots=True)
class SimonArchivePage:
    url: str
    page_number: int
    page_count: int
    advertised_posts: int
    entry_urls: tuple[str, ...]
    sha256: str
    byte_length: int


def parse_simon_archive_page(payload: bytes | str, *, page_number: int = 1) -> SimonArchivePage:
    """Extract a bounded page without assuming a truncated feed covers the archive."""
    if type(page_number) is not int or not 1 <= page_number <= MAX_ARCHIVE_PAGES:
        raise ValueError("archive page number is outside the bounded inventory")
    raw = payload.encode("utf-8") if isinstance(payload, str) else payload
    policy = SimonCorpusPolicy()
    if not 0 < len(raw) <= policy.max_feed_bytes:
        raise ValueError("archive page exceeds byte limit or is empty")
    parser = _ArchiveParser()
    parser.feed(raw.decode("utf-8"))
    parser.close()
    if len(parser.totals) != 1 or len(parser.pagination) != 1:
        raise ValueError("archive page must expose one post count and pagination record")
    current, total = parser.pagination[0]
    if (
        current != page_number
        or not current <= total <= MAX_ARCHIVE_PAGES
        or not 1 <= parser.totals[0] <= policy.max_entries
        or not 1 <= len(parser.urls) <= policy.max_entries
    ):
        raise ValueError("archive page or population is inconsistent or outside its bound")
    return SimonArchivePage(
        ARCHIVE_URL if page_number == 1 else f"{ARCHIVE_URL}?page={page_number}",
        current,
        total,
        parser.totals[0],
        tuple(sorted(parser.urls)),
        content_hash(raw),
        len(raw),
    )


def compare_archive_feed(
    pages: Iterable[SimonArchivePage], corpus: SimonAtomCorpus
) -> dict[str, Any]:
    """Report complete index coverage separately from feed or commentary coverage."""
    values = sorted(islice(pages, MAX_ARCHIVE_PAGES + 1), key=lambda page: page.page_number)
    if not values or len(values) > MAX_ARCHIVE_PAGES:
        raise ValueError("archive coverage requires a nonempty bounded page inventory")
    if len({page.page_number for page in values}) != len(values):
        raise ValueError("archive inventory contains a duplicate page")
    expected = values[0]
    if any(
        page.page_count != expected.page_count or page.advertised_posts != expected.advertised_posts
        for page in values
    ):
        raise ValueError("archive pagination or advertised population changed during retrieval")
    archive_counts = Counter(url for page in values for url in page.entry_urls)
    archive_urls = set(archive_counts)
    # Validate conflicting repeated IDs without erasing duplicate source records
    # before the coverage report's duplicate gate can inspect them.
    deduplicate_entries(corpus.entries)
    feed_counts = Counter(_entry_url(entry.url) for entry in corpus.entries)
    feed_urls = set(feed_counts)
    missing_pages = sorted(set(range(1, expected.page_count + 1)) - {p.page_number for p in values})
    duplicates = sorted(url for url, count in archive_counts.items() if count > 1)
    complete = (
        not missing_pages and not duplicates and len(archive_urls) == expected.advertised_posts
    )
    payload = {
        "schema_version": "1.0.0",
        "source_id": "simon-tag-archive",
        "scope": "bibliographic archive index, not source text, NLP ideas or linked artifacts",
        "archive_complete": complete,
        "feed_complete": complete
        and feed_urls == archive_urls
        and max(feed_counts.values(), default=0) <= 1,
        "advertised_posts": expected.advertised_posts,
        "archive_posts": len(archive_urls),
        "feed_posts": len(feed_urls),
        "missing_pages": missing_pages,
        "duplicate_archive_urls": duplicates,
        "duplicate_feed_urls": sorted(url for url, count in feed_counts.items() if count > 1),
        "missing_from_feed": sorted(archive_urls - feed_urls),
        "missing_from_archive": sorted(feed_urls - archive_urls),
        "archive_urls": sorted(archive_urls),
        "pages": [asdict(page) for page in values],
        "feed": corpus.summary(),
        "rights_status": "metadata-only",
        "raw_content_exported": False,
        "empirical_release_claim_permitted": False,
    }
    return payload | {"report_hash": content_hash(payload)}
