from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract


@pytest.fixture
def preparer(root: Path, monkeypatch):
    monkeypatch.syspath_prepend(str(root / "scripts"))
    spec = importlib.util.spec_from_file_location(
        "ontology_acceptance_preparation", root / "scripts/prepare_ontology_acceptance.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_packet_preserves_source_distinctions_and_contains_no_human_evidence(
    root: Path, tmp_path: Path, preparer
):
    first, second = tmp_path / "first", tmp_path / "second"
    result = preparer.prepare(root, first)
    assert result == preparer.prepare(root, second)
    for path in first.rglob("*"):
        if path.is_file():
            assert path.read_bytes() == (second / path.relative_to(first)).read_bytes()
    for record in result["files"]:
        assert hashlib.sha256((first / record["path"]).read_bytes()).hexdigest() == record["sha256"]
    for name in (
        "expert-review.csv",
        "question-review.csv",
        "annotation-template.csv",
        "analysis-template.json",
    ):
        assert (first / name).read_bytes() == (
            root / preparer.TRACK / "review-templates" / name
        ).read_bytes()
    assert result["counts"]["ontologies"] == 7
    assert result["counts"]["concepts"] == 76
    assert result["counts"]["relations"] == 22
    assert result["counts"]["natural_language_questions"] == 14
    assert result["collection_authorized"] is False
    assert result["human_annotations_collected"] == 0
    assert result["expert_review_complete"] is False
    assert result["evidence_level"] == "E2"
    assert result["baseline_revision"] == "06713ef8a630492d5d27075365a7b7fec863acd3"
    assert "source_revision" not in result
    with (first / "expert-review.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == result["counts"]["expert_review_rows"]
    assert all(not row[field] for row in rows for field in preparer.HUMAN_FIELDS)
    leg = {
        row["ontology_id"]: row
        for row in rows
        if row["term_id"] == "pelican" and row["feature"] == "leg"
    }
    assert leg["pb:animal"]["effective_tier"] == "necessary"
    assert leg["pb:pelican"]["effective_tier"] == "common"
    assert leg["pb:animal"]["declaration_origin"] == "bird:required_features"
    assert leg["pb:pelican"]["declaration_origin"] == "pelican:feature_requirements"
    assert any(row["term_kind"] == "concept" and not row["feature"] for row in rows)
    assert any(row["term_kind"] == "relation" and row["feature"] for row in rows)
    with (first / "annotation-template.csv").open(newline="") as handle:
        assert list(csv.DictReader(handle)) == []
    analysis = json.loads((first / "analysis-template.json").read_text())
    assert all(value is None for value in analysis["estimates"].values())
    assert analysis["accepted_for_empirical_analysis"] is False
    cases = json.loads((first / "competency-check.json").read_text())
    assert len(cases["cases"]) == 4 and all(case["passed"] for case in cases["cases"])
    assert cases["natural_language_validated"] is False
    namespace = json.loads((first / "namespace/manifest.json").read_text())
    assert namespace["registered"] is False
    assert len(namespace["trace_cases"]) == 108
    with pytest.raises(FileExistsError, match="new directory"):
        preparer.prepare(root, first)


@pytest.mark.parametrize(
    "change", ["ontology", "protocol", "missing-source", "authorization", "executing-source"]
)
def test_changed_or_incomplete_lock_fails_before_writing(
    root: Path, tmp_path: Path, preparer, change: str
):
    copied = tmp_path / "source"
    lock = json.loads((root / preparer.LOCK_PATH).read_text())
    for relative in [*lock["inputs"], preparer.LOCK_PATH]:
        target = copied / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / relative, target)
    if change in {"ontology", "protocol"}:
        relative = (
            "benchmark/ontologies/animal.json" if change == "ontology" else preparer.PROTOCOL_PATH
        )
        path = copied / relative
        path.write_bytes(path.read_bytes() + b"\n")
    elif change == "missing-source":
        lock["inputs"].pop("benchmark/ontologies/animal.json")
        (copied / preparer.LOCK_PATH).write_text(json.dumps(lock))
    elif change == "executing-source":
        relative = "src/pelicanbench/ontology.py"
        path = copied / relative
        path.write_bytes(path.read_bytes() + b"\n# A different checkout.\n")
        lock["inputs"][relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        (copied / preparer.LOCK_PATH).write_text(json.dumps(lock))
    else:
        lock["collection_authorized"] = True
        (copied / preparer.LOCK_PATH).write_text(json.dumps(lock))
    output = tmp_path / "packet"
    with pytest.raises(ValueError, match="lock"):
        preparer.prepare(copied, output)
    assert not output.exists()
