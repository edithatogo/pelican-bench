from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from pelicanbench.publication import build_publication_bundle, source_registry_to_csl

pytestmark = pytest.mark.unit


def _inputs(root: Path) -> tuple[dict, dict]:
    return (
        json.loads((root / "data/sources/source-registry.json").read_text()),
        json.loads((root / "publications/arxiv/reference-metadata-corrections.json").read_text()),
    )


def test_primary_metadata_correction_does_not_rewrite_historical_registry(root: Path) -> None:
    registry, corrections = _inputs(root)
    original = copy.deepcopy(registry)
    result = source_registry_to_csl(registry, metadata_corrections=corrections)
    reference = next(item for item in result if item["id"] == "rareinsights-agentic")
    assert reference["title"] == "What a Pelican on a Bike Can Tell Us About Agentic AI"
    assert reference["author"] == [{"literal": "Dylan A Mordaunt"}]
    assert reference["issued"] == {"date-parts": [[2026, 4, 19]]}
    assert "DOI" not in reference
    assert registry == original
    assert sorted(item["id"] for item in result) == sorted(
        item["source_id"] for item in registry["sources"]
    )
    legacy = source_registry_to_csl(registry)
    unchanged = next(item for item in legacy if item["id"] == "rareinsights-agentic")
    assert unchanged["title"] == "What a pelican on a bike can't tell you about AI"


@pytest.mark.parametrize(
    "change",
    [
        "title",
        "url",
        "unknown-id",
        "duplicate-source",
        "duplicate-correction",
        "verification-url",
        "scope",
        "human-review",
    ],
)
def test_correction_rejects_stale_ambiguous_or_unearned_binding(root: Path, change: str) -> None:
    registry, corrections = _inputs(root)
    reference = next(
        item for item in registry["sources"] if item["source_id"] == "rareinsights-agentic"
    )
    correction = corrections["corrections"][0]
    if change in {"title", "url"}:
        reference[change] = "changed since metadata verification"
    elif change == "unknown-id":
        correction["source_id"] = "not-in-registry"
    elif change == "duplicate-source":
        registry["sources"].append(copy.deepcopy(reference))
    elif change == "duplicate-correction":
        corrections["corrections"].append(copy.deepcopy(correction))
    elif change == "verification-url":
        correction["verification_url"] = "https://example.invalid/different-post"
    elif change == "scope":
        correction["scope"] = "rights-clearance"
    else:
        correction["human_review_performed"] = True
    with pytest.raises(ValueError):
        source_registry_to_csl(registry, metadata_corrections=corrections)


def test_bundle_bibtex_and_both_csl_exports_use_the_verified_metadata(
    root: Path, tmp_path: Path
) -> None:
    destination = tmp_path / "publication"
    build_publication_bundle(root, destination)
    csl_path = destination / "references/references.csl.json"
    assert csl_path.read_bytes() == (destination / ".sourceright/references.csl.json").read_bytes()
    reference = next(
        item for item in json.loads(csl_path.read_text()) if item["id"] == "rareinsights-agentic"
    )
    bibliography = (destination / "arxiv/paper/references.bib").read_text()
    assert "{" + reference["title"] + "}" in bibliography
    assert "date    = {2026-04-19}" in bibliography
    assert (destination / "arxiv/paper/reference-metadata-corrections.json").read_bytes() == (
        root / "publications/arxiv/reference-metadata-corrections.json"
    ).read_bytes()
    assert json.loads((destination / ".sourceright/references.verification.json").read_text()) == {
        "schema_version": "sourceright.verification.v1",
        "references": {},
    }
