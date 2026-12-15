from __future__ import annotations

from operator import itemgetter
from pathlib import Path

import pytest

from pelicanbench.corpus import annotate_document, corpus_summary
from pelicanbench.io import read_jsonl

pytestmark = pytest.mark.edge


def record(**changes):
    return {
        "source_id": "project-original-shared-source",
        "record_id": "document-a",
        "text": "The pelican bill is long.",
    } | changes


identifiers = itemgetter("annotation_id", "idea_id")


@pytest.mark.parametrize(
    "changes",
    [
        {"record_id": "document-b"},
        {"record_id": "document-b", "text": "The pelican foot is short."},
        {"text": "The pelican foot is short."},
        {"source_id": "project-original-another-source"},
    ],
)
def test_distinct_documents_and_revisions_cannot_share_annotation_or_idea_identity(changes):
    original = annotate_document(record(), pipeline_version="0.2.0")
    different = annotate_document(record(**changes), pipeline_version="0.2.0")
    assert original["categories"] == different["categories"] == ["anatomy"]
    assert original["relations"] == different["relations"] == []
    assert all(
        left != right
        for left, right in zip(identifiers(original), identifiers(different), strict=True)
    )
    assert original["pipeline_version"] == different["pipeline_version"] == "0.2.0"


def test_identity_replay_ignores_capture_clock_and_unrelated_bibliographic_fields(monkeypatch):
    monkeypatch.setattr("pelicanbench.corpus.utc_now_iso", lambda: "2026-12-15T10:00:00Z")
    first = annotate_document(record(title="Original title"), pipeline_version="0.2.0")
    monkeypatch.setattr("pelicanbench.corpus.utc_now_iso", lambda: "2026-12-16T10:00:00Z")
    replay = annotate_document(
        record(title="Corrected title", date="2026-12-16"), pipeline_version="0.2.0"
    )
    assert identifiers(first) == identifiers(replay)
    assert first["created_at"] != replay["created_at"]
    assert first["record_id"] == "document-a"
    assert first["identity_basis"] == "source-record-and-text"
    assert first["source_span"] == {"start": 0, "end": len(record()["text"])}


def test_missing_record_id_uses_explicit_content_identity_without_claiming_a_publication():
    first_input = record()
    first_input.pop("record_id")
    first = annotate_document(first_input, pipeline_version="0.2.0")
    replay = annotate_document(first_input, pipeline_version="0.2.0")
    other = annotate_document(
        first_input | {"text": "The pelican foot is short."}, pipeline_version="0.2.0"
    )
    assert identifiers(first) == identifiers(replay)
    assert all(
        left != right for left, right in zip(identifiers(first), identifiers(other), strict=True)
    )
    assert first["record_id"] == "content:" + first["text_hash"]
    assert first["identity_basis"] == "source-and-text"


@pytest.mark.parametrize("field", ["source_id", "record_id"])
@pytest.mark.parametrize("value", [None, "", "   ", 123, ["document"]])
def test_supplied_identity_must_be_a_nonempty_string(field, value):
    with pytest.raises(ValueError, match=field):
        annotate_document(record(**{field: value}), pipeline_version="0.2.0")


@pytest.mark.parametrize("value", [None, 123, ["text"]])
def test_text_is_not_silently_coerced_into_a_new_content_identity(value):
    with pytest.raises(ValueError, match="text"):
        annotate_document(record(text=value), pipeline_version="0.2.0")


@pytest.mark.parametrize("version", ["", "0.0.0", "0.3.0", "future"])
def test_unknown_annotation_pipeline_versions_fail_closed(version):
    with pytest.raises(ValueError, match="pipeline version"):
        annotate_document(record(), pipeline_version=version)


def test_legacy_replay_and_identity_bridge_preserve_existing_fixture_semantics(
    root: Path, monkeypatch
):
    monkeypatch.setattr("pelicanbench.corpus.utc_now_iso", lambda: "2026-12-15T10:00:00Z")
    records = read_jsonl(root / "data/fixtures/corpus.jsonl")
    legacy = [annotate_document(item, pipeline_version="0.1.0") for item in records]
    current = [annotate_document(item, pipeline_version="0.2.0") for item in records]
    # Frozen IDs observed from the original implementation before this repair.
    assert [identifiers(item) for item in legacy] == [
        ("ann:fixture-001", "idea:54fe1907c72d"),
        ("ann:fixture-002", "idea:7c56e17b7682"),
        ("ann:fixture-003", "idea:c182ae03bb62"),
    ]
    for before, after in zip(legacy, current, strict=True):
        assert before["pipeline_version"] == "0.1.0"
        assert after["legacy_ids"] == {
            "pipeline_version": "0.1.0",
            "annotation_id": before["annotation_id"],
            "idea_id": before["idea_id"],
        }
        assert not {"record_id", "identity_basis", "source_span", "legacy_ids"} & before.keys()
        for key in before.keys() - {"annotation_id", "idea_id", "pipeline_version"}:
            assert before[key] == after[key]
    assert corpus_summary(legacy) == corpus_summary(current)


def test_legacy_identity_mapping_is_explicitly_many_to_one_for_colliding_old_documents():
    left = annotate_document(record(), pipeline_version="0.2.0")
    right = annotate_document(
        record(record_id="document-b", text="The pelican foot is short."), pipeline_version="0.2.0"
    )
    assert identifiers(left) != identifiers(right)
    assert left["legacy_ids"] == right["legacy_ids"]


def test_default_api_preserves_frozen_cli_legacy_output(root: Path, monkeypatch):
    monkeypatch.setattr("pelicanbench.corpus.utc_now_iso", lambda: "2026-12-15T10:00:00Z")
    for item in read_jsonl(root / "data/fixtures/corpus.jsonl"):
        assert annotate_document(item) == annotate_document(item, pipeline_version="0.1.0")
