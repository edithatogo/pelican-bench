"""The local author package binds citations, illustrations and unearned claims."""

from __future__ import annotations

import json
from xml.etree import ElementTree

import pytest

from pelicanbench.io import file_hash
from pelicanbench.publication import build_publication_bundle


def test_author_package_has_bound_accessible_assets_and_canonical_citations(root, tmp_path):
    output = tmp_path / "publication"
    manifest = build_publication_bundle(root, output)
    paper = output / "arxiv/paper"
    csl = json.loads((output / "references/references.csl.json").read_text())
    bib = (paper / "references.bib").read_text()
    assert bib == (root / "publications/arxiv/references.bib").read_text()
    assert all("@misc{" + item["id"] + "," in bib for item in csl)
    krita = bib.split("@misc{krita-cli,", 1)[1].split("\n}", 1)[0]
    assert "year" not in krita and "date" not in krita
    assert "year    = {2026}" in bib and "date    = {2026-04-19}" in bib
    assert r"\& CLI" in bib
    provenance = json.loads((paper / "figures/provenance.json").read_text())
    assert provenance["empirical_results"] == "pending-not-reported"
    assert provenance["human_review_performed"] is False
    assert provenance["external_writes_executed"] is False
    for relative, digest in provenance["inputs"].items():
        assert file_hash(root / relative) == digest
    for name, record in provenance["assets"].items():
        assert file_hash(paper / "figures" / name) == record["sha256"]
        assert record["description"] and record["kind"] == "methods-illustration"
    svg = ElementTree.parse(paper / "figures/provenance-figure.svg").getroot()
    ns = {"svg": "http://www.w3.org/2000/svg"}
    assert svg.find("svg:title", ns).text
    assert svg.find("svg:desc", ns).text == provenance["description"]
    assert svg.attrib["role"] == "img"
    commitment = json.loads((root / "benchmark/tasks/v1-candidate-commitment.json").read_text())
    table = (paper / "figures/evidence-table.tex").read_text()
    assert f"{commitment['prompt_count']} prompt tasks" in table
    assert f"{commitment['scenario_count']} scenarios" in table
    files = {record.path for record in manifest.files}
    assert "arxiv/paper/author-review-checklist.md" in files
    assert "arxiv/paper/figures/provenance.json" in files
    assert "metadata/LICENSE" in files


def test_generated_bibliography_preserves_unknowns_and_escapes_tex():
    from pelicanbench.publication import csl_to_bibtex

    result = csl_to_bibtex(
        [{"id": "source-a", "title": "An A&B_{C}% study", "URL": "https://example.org/a_b"}]
    )
    assert r"A\&B\_\{C\}\%" in result
    assert "year" not in result and "author" not in result


def test_unknown_manuscript_citation_is_rejected():
    from pelicanbench.publication import validate_manuscript_citations

    with pytest.raises(ValueError, match="unknown manuscript citation"):
        validate_manuscript_citations(r"\cite{known,missing}", [{"id": "known"}])
    validate_manuscript_citations(r"\cite{known}", [{"id": "known"}])


@pytest.mark.parametrize(
    "field,value",
    [
        ("id", "bad key"),
        ("URL", "http://example.org"),
        ("URL", "https://example.org/{bad}"),
    ],
)
def test_bibliography_rejects_unsupported_print_inputs(field, value):
    from pelicanbench.publication import csl_to_bibtex

    record = {"id": "valid", "title": "Source", "URL": "https://example.org"}
    record[field] = value
    with pytest.raises(ValueError):
        csl_to_bibtex([record])
