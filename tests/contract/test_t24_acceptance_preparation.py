from __future__ import annotations

import runpy
import shutil

import pytest

from pelicanbench.io import read_json, read_jsonl, write_json, write_jsonl

pytestmark = pytest.mark.contract


@pytest.fixture
def preparation(root):
    return runpy.run_path(str(root / "scripts/prepare_t24_acceptance.py"))


@pytest.fixture
def copied_inputs(root, tmp_path, preparation):
    shutil.copytree(root / "data", tmp_path / "data")
    for relative in preparation["INPUTS"]:
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / relative, destination)
    return tmp_path


def test_current_packet_is_reproducible_and_does_not_admit_metadata(root, preparation):
    report = preparation["build_packet"](root)
    assert report == read_json(root / preparation["RECEIPT"])
    assert report == preparation["build_packet"](root)
    assert report["inventory"] == {
        "archive_records": 164,
        "feed_records": 30,
        "unique_post_urls": 164,
        "exact_url_associations": 30,
        "archive_without_feed": 134,
        "feed_outside_archive": 0,
        "retained_commentary_documents": 0,
        "eligible_commentary_documents": 0,
    }
    assert report["empirical_acceptance"] == "blocked"
    assert report["study"]["required_documents"] == 100
    assert report["study"]["required_annotators_per_document"] == 2
    assert report["study"]["selected_documents"] == []
    assert all(
        item["archive_record_id"] != item["feed_record_id"]
        and item["text_revision_equivalence"] == "unestablished"
        and set(item)
        == {
            "url",
            "archive_record_id",
            "feed_record_id",
            "feed_content_sha256",
            "text_revision_equivalence",
        }
        for item in report["url_associations"]
    )


@pytest.mark.parametrize("inventory", ["ARCHIVE_METADATA", "FEED_METADATA"])
def test_duplicate_urls_fail_instead_of_inflating_the_study(copied_inputs, preparation, inventory):
    path = copied_inputs / preparation[inventory]
    rows = read_jsonl(path)
    rows.append(rows[0] | {"record_id": "duplicate-publication-identity"})
    write_jsonl(path, rows)
    with pytest.raises(ValueError, match="duplicate URL or record identity"):
        preparation["build_packet"](copied_inputs)


def test_restricted_text_is_rejected_before_receipt_write(copied_inputs, preparation):
    path = copied_inputs / preparation["FEED_METADATA"]
    rows = read_jsonl(path)
    rows[0]["content_text"] = "Project-original sentinel testing a forbidden field."
    write_jsonl(path, rows)
    output = copied_inputs / "must-not-exist.json"
    with pytest.raises(ValueError, match="rights audit failed"):
        preparation["main"](["--root", str(copied_inputs), "--output", str(output)])
    assert not output.exists()


def test_source_binding_detects_metadata_drift(copied_inputs, preparation):
    before = preparation["build_packet"](copied_inputs)
    write_json(copied_inputs / preparation["RECEIPT"], before)
    path = copied_inputs / preparation["REGISTRY"]
    registry = read_json(path)
    registry["sources"][0]["notes"] += " Bibliographic clarification."
    write_json(path, registry)
    after = preparation["build_packet"](copied_inputs)
    assert before["source_bindings"] != after["source_bindings"]
    assert after["empirical_acceptance"] == "blocked"
    with pytest.raises(ValueError, match="preparation receipt is stale"):
        preparation["main"](["--root", str(copied_inputs), "--check"])


def test_permission_change_requires_new_review_not_automatic_admission(copied_inputs, preparation):
    path = copied_inputs / preparation["REGISTRY"]
    registry = read_json(path)
    registry["sources"][0]["rights_status"] = "permission-granted"
    write_json(path, registry)
    with pytest.raises(ValueError, match="metadata-only preparation scope changed"):
        preparation["build_packet"](copied_inputs)
