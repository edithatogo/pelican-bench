from __future__ import annotations

import runpy
from pathlib import Path

import pytest

from pelicanbench.simon_archive import (
    compare_archive_feed,
    parse_simon_archive_page,
)
from pelicanbench.simon_corpus import parse_simon_atom

pytestmark = pytest.mark.integration


def page(number=1, total=2, posts=3, urls=("/2026/Jan/1/one/", "/2026/Jan/2/two/")):
    links = "".join(f'<a href="{url}" rel="bookmark">#</a>' for url in urls)
    return (
        f'<h2>{posts} posts tagged "pelican-riding-a-bicycle"</h2>{links}'
        f'<span class="current">page {number} / {total}</span>'
        '<a href="/2026/Jan/3/not-an-entry/">Related article</a>'
        "<p>A restricted source body that must never be exported.</p>"
    )


def feed(urls):
    return parse_simon_atom(
        '<feed xmlns="http://www.w3.org/2005/Atom"><title>Fixture</title>'
        + "".join(
            f'<entry><id>{url}</id><link href="https://simonwillison.net{url}"/>'
            "<title>Fixture</title><content>Restricted source body</content></entry>"
            for url in urls
        )
        + "</feed>"
    )


def test_complete_archive_identifies_feed_omissions_without_exporting_commentary():
    pages = [
        parse_simon_archive_page(page()),
        parse_simon_archive_page(page(2, urls=("/2026/Jan/3/three/",)), page_number=2),
    ]
    report = compare_archive_feed(pages, feed(["/2026/Jan/1/one/"]))
    assert report["archive_complete"] is True
    assert report["feed_complete"] is False
    assert report["archive_posts"] == 3
    assert report["feed_posts"] == 1
    assert len(report["missing_from_feed"]) == 2
    assert report["missing_pages"] == []
    assert "Restricted source body" not in str(report)
    assert "not-an-entry" not in str(report)
    assert report == compare_archive_feed(reversed(pages), feed(["/2026/Jan/1/one/"]))
    assert not report["empirical_release_claim_permitted"]


def test_incomplete_or_overlapping_pages_cannot_claim_archive_coverage():
    first = parse_simon_archive_page(page())
    partial = compare_archive_feed([first], feed(["/2026/Jan/1/one/"]))
    assert partial["archive_complete"] is False and partial["missing_pages"] == [2]
    overlap = parse_simon_archive_page(page(2, urls=("/2026/Jan/1/one/",)), page_number=2)
    report = compare_archive_feed([first, overlap], feed(["/2026/Jan/1/one/"]))
    assert report["archive_complete"] is False
    assert report["duplicate_archive_urls"] == ["https://simonwillison.net/2026/Jan/1/one/"]


@pytest.mark.parametrize(
    "payload",
    [
        "<html>temporary error page</html>",
        page(number=2),
        page(total=51),
        page(urls=("https://other.example/2026/Jan/1/copied/",)),
    ],
)
def test_wrong_or_unbounded_page_fails_closed(payload):
    with pytest.raises(ValueError):
        parse_simon_archive_page(payload)


def test_changed_archive_population_and_duplicate_pages_cannot_be_silently_combined():
    first = parse_simon_archive_page(page())
    changed = parse_simon_archive_page(page(2, posts=4), page_number=2)
    with pytest.raises(ValueError, match="changed"):
        compare_archive_feed([first, changed], feed([]))
    with pytest.raises(ValueError, match="duplicate page"):
        compare_archive_feed([first, first], feed([]))
    with pytest.raises(ValueError, match="nonempty"):
        compare_archive_feed([], feed([]))


def test_complete_feed_is_distinct_from_complete_archive_index():
    urls = ("/2026/Jan/1/one/", "/2026/Jan/2/two/")
    report = compare_archive_feed(
        [parse_simon_archive_page(page(total=1, posts=2, urls=urls))], feed(urls)
    )
    assert report["archive_complete"] and report["feed_complete"]
    assert report["missing_from_feed"] == report["missing_from_archive"] == []


@pytest.mark.parametrize(
    "urls",
    [
        ("/2026/Jan/1/one/", "/2026/Jan/1/one/"),
        ("/2026/Jan/1/one/", "/2026/Jan/1/one/#duplicate"),
    ],
)
def test_duplicate_feed_records_cannot_claim_complete_coverage(urls):
    archive = parse_simon_archive_page(page(total=1, posts=1, urls=("/2026/Jan/1/one/",)))
    corpus = feed(urls)
    report = compare_archive_feed([archive], corpus)
    assert report["archive_complete"]
    assert report["feed"]["entry_count"] == 2
    assert report["feed_posts"] == 1
    assert report["duplicate_feed_urls"] == ["https://simonwillison.net/2026/Jan/1/one/"]
    assert not report["feed_complete"]


def test_duplicate_entry_conflicts_remain_errors_before_coverage_reporting():
    corpus = parse_simon_atom(
        '<feed xmlns="http://www.w3.org/2005/Atom"><title>Fixture</title>'
        + "".join(
            "<entry><id>same-entry</id>"
            '<link href="https://simonwillison.net/2026/Jan/1/one/"/>'
            f"<title>Fixture</title><content>{body}</content></entry>"
            for body in ("First fixture body", "Changed fixture body")
        )
        + "</feed>"
    )
    archive = parse_simon_archive_page(page(total=1, posts=1, urls=("/2026/Jan/1/one/",)))
    with pytest.raises(ValueError, match="conflicting content hashes"):
        compare_archive_feed([archive], corpus)


@pytest.mark.parametrize("changed", [False, True])
def test_acquisition_binds_pages_and_preserves_metadata_only_exports(
    tmp_path, monkeypatch, changed
):
    from pelicanbench.simon_archive import ARCHIVE_URL
    from pelicanbench.simon_corpus import DEFAULT_SIMON_ATOM_URL

    acquire = runpy.run_path(str(Path(__file__).parents[2] / "scripts/audit_simon_archive.py"))[
        "acquire_archive"
    ]
    first_calls = 0

    def fetch(url):
        nonlocal first_calls
        if url == ARCHIVE_URL:
            first_calls += 1
            return page(posts=4 if changed and first_calls == 2 else 3).encode()
        if url == f"{ARCHIVE_URL}?page=2":
            return page(2, urls=("/2026/Jan/3/three/",)).encode()
        assert url == DEFAULT_SIMON_ATOM_URL
        return (
            b'<feed xmlns="http://www.w3.org/2005/Atom"><title>Fixture</title>'
            b'<entry><id>one</id><link href="https://simonwillison.net/2026/Jan/1/one/"/>'
            b"<title>Fixture</title><content>Restricted source body</content></entry></feed>"
        )

    monkeypatch.setitem(acquire.__globals__, "fetch_atom", fetch)
    output = tmp_path / "snapshot"
    if changed:
        with pytest.raises(ValueError, match="changed during acquisition"):
            acquire(output)
        assert not output.exists()
    else:
        report = acquire(output)
        assert report["first_page_rechecked"] and report["archive_complete"]
        assert first_calls == 2
        assert report["retrieval_finished_at"] >= report["retrieval_started_at"]
        assert all(
            "restricted source body" not in path.read_text().lower() for path in output.iterdir()
        )
        with pytest.raises(ValueError, match="new output directory"):
            acquire(output)
