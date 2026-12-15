from __future__ import annotations

import json
from pathlib import Path

import pytest

from pelicanbench.source_rights import audit_sourced_artifacts

pytestmark = pytest.mark.edge


@pytest.fixture
def metadata_project(tmp_path: Path) -> Path:
    sources = tmp_path / "data/sources"
    sources.mkdir(parents=True)
    (sources / "rights-ledger.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0.0",
                "decisions": [
                    {"source_id": "restricted-fixture", "decision": "link-only-until-review"}
                ],
            }
        )
    )
    (tmp_path / "data/derived").mkdir()
    return tmp_path


def _write_record(root: Path, fields: dict[str, object]) -> None:
    record = {"source_id": "restricted-fixture", **fields}
    (root / "data/derived/metadata.jsonl").write_text(json.dumps(record) + "\n")


@pytest.mark.parametrize(
    "field",
    [
        "record_id",
        "entry_id",
        "title",
        "author",
        "url",
        "published_at",
        "updated_at",
        "content_sha256",
        "categories",
    ],
)
def test_bibliographic_field_names_do_not_authorize_raw_artwork(
    metadata_project: Path, field: str
) -> None:
    # This complete SVG is authored here; no restricted artwork is copied.
    svg = '<svg xmlns="http://www.w3.org/2000/svg"><circle r="2"/></svg>'
    _write_record(metadata_project, {field: [svg] if field == "categories" else svg})
    report = audit_sourced_artifacts(metadata_project)
    assert not report.passed
    assert {finding.code for finding in report.findings} == {"rights-use-incompatible"}


@pytest.mark.parametrize(
    "fields",
    [
        {"title": "Source paragraph. " * 100},
        {"title": "é" * 257},
        {"author": "A" * 257},
        {"title": "First line\nSecond line"},
        {"author": "Name\x7fhidden"},
        {"title": "Unpaired surrogate \ud800"},
        {"categories": ["tag"] * 65},
        {"categories": ["é" * 65]},
        {"categories": [None]},
        {"categories": [{"title": "Nested fixture content"}]},
        {"categories": ["<p>Copied fixture text</p>"]},
        {"title": "data:image/svg+xml;base64,PHN2Zy8+"},
        {"url": "data:image/svg+xml;base64,PHN2Zy8+"},
        {"url": "javascript:alert(1)"},
        {"url": "a copied paragraph in a URL field"},
        {"url": "https://user:password@example.invalid/post"},
        {"url": "https://[invalid/post"},
        {"content_sha256": "copied fixture content"},
        {"published_at": "copied fixture content"},
        {"updated_at": "2026-02-30T00:00:00Z"},
    ],
)
def test_link_only_metadata_rejects_payloads_and_malformed_typed_values(
    metadata_project: Path, fields: dict[str, object]
) -> None:
    _write_record(metadata_project, fields)
    report = audit_sourced_artifacts(metadata_project)
    assert not report.passed
    assert {finding.code for finding in report.findings} == {"rights-use-incompatible"}


@pytest.mark.parametrize("url", ["", "http://example.invalid/post", "https://example.invalid/post"])
def test_plain_bibliographic_metadata_preserves_supported_atom_values(
    metadata_project: Path, url: str
) -> None:
    _write_record(
        metadata_project,
        {
            "record_id": "simon:fixture",
            "entry_id": "tag:example.invalid,2026:fixture",
            "title": "Metadata: Data: é, p < 0.05, x < y and y > z",
            "author": "Renée Example",
            "url": url,
            "published_at": "2026-12-15T18:00:00+10:00",
            "updated_at": None,
            "categories": ["accessibility", "français"],
            "content_present": True,
            "content_sha256": "sha256:" + "a" * 64,
            "content_text": None,
            "rights_status": "metadata-only",
        },
    )
    assert audit_sourced_artifacts(metadata_project).passed
