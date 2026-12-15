from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from pelicanbench.hub_publication import (
    MAX_FILE_BYTES,
    SURFACE_SOURCES,
    prepare_hub_snapshot,
    verify_hub_snapshot,
)


def copy_sources(root: Path, destination: Path, surface: str = "dataset") -> Path:
    for relative in SURFACE_SOURCES[surface].values():
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / relative, target)
    return destination


@pytest.mark.parametrize("surface", ["dataset", "explorer"])
def test_exact_snapshot_readback_is_deterministic_and_not_an_empirical_release(root, surface):
    first, payload = prepare_hub_snapshot(root, surface, "a" * 40)
    assert prepare_hub_snapshot(root, surface, "a" * 40) == (first, payload)
    assert set(payload) == {*SURFACE_SOURCES[surface], "publication-manifest.json"}
    received = {**payload, ".gitattributes": b"managed by the Hub\n"}
    receipt = verify_hub_snapshot(first, payload, received, "b" * 40)
    assert receipt["files_verified"] == len(payload)
    assert receipt["remote_revision"] == "b" * 40
    assert receipt["empirical_claim"] is False
    assert receipt["participant_collection"] is False
    assert first.publication_kind == "development-snapshot"


@pytest.mark.parametrize("commit", ["main", "a" * 39, "g" * 40, "a" * 40 + "\n"])
def test_mutable_or_invalid_source_and_remote_identifiers_are_rejected(root, commit):
    with pytest.raises(ValueError, match="immutable"):
        prepare_hub_snapshot(root, "dataset", commit)
    snapshot, payload = prepare_hub_snapshot(root, "dataset", "a" * 40)
    with pytest.raises(ValueError, match="immutable"):
        verify_hub_snapshot(snapshot, payload, payload, commit)


@pytest.mark.parametrize(
    "change", ["missing", "directory", "large", "file-link", "parent-link", "utf8"]
)
def test_bad_source_is_rejected_before_snapshot_creation(root, tmp_path, change):
    project = copy_sources(root, tmp_path / "source")
    path = project / "hf/dataset/eval.yaml"
    if change == "missing":
        path.unlink()
    elif change == "directory":
        path.unlink()
        path.mkdir()
    elif change == "large":
        path.write_bytes(b"x" * (MAX_FILE_BYTES + 1))
    elif change == "utf8":
        path.write_bytes(b"\xff")
    elif change == "file-link":
        path.unlink()
        path.symlink_to(root / "hf/dataset/eval.yaml")
    else:
        (project / "hf/dataset").rename(project / "hf/saved-dataset")
        (project / "hf/dataset").symlink_to(project / "hf/saved-dataset", target_is_directory=True)
    with pytest.raises((ValueError, UnicodeDecodeError)):
        prepare_hub_snapshot(project, "dataset", "a" * 40)


@pytest.mark.parametrize(
    "change",
    [
        "private",
        "coerced",
        "missing-public",
        "duplicate",
        "empty",
        "too-many",
        "invalid",
        "non-object",
    ],
)
def test_task_export_preserves_explicit_public_boundary(root, tmp_path, change):
    project = copy_sources(root, tmp_path)
    path = project / "benchmark/tasks/public-anchor.jsonl"
    task = json.loads(path.read_text().splitlines()[0])
    if change == "private":
        task["public"] = False
    elif change == "coerced":
        task["public"] = "true"
    elif change == "missing-public":
        del task["public"]
    elif change == "invalid":
        task["difficulty"] = -1
    elif change == "non-object":
        task = []
    text = json.dumps(task) + "\n"
    path.write_text({"empty": "", "duplicate": text * 2, "too-many": text * 1001}.get(change, text))
    with pytest.raises(ValueError):
        prepare_hub_snapshot(project, "dataset", "a" * 40)


@pytest.mark.parametrize("change", ["missing", "extra", "changed", "manifest"])
def test_incomplete_changed_or_unmanaged_remote_snapshot_never_gets_a_receipt(root, change):
    snapshot, payload = prepare_hub_snapshot(root, "dataset", "a" * 40)
    received = dict(payload)
    if change == "missing":
        del received["README.md"]
    elif change == "extra":
        received["private-responses.jsonl"] = b"must never be exported"
    elif change == "manifest":
        received["publication-manifest.json"] = b"{}"
    else:
        received["README.md"] += b"changed"
    with pytest.raises(ValueError, match="remote file"):
        verify_hub_snapshot(snapshot, payload, received, "b" * 40)


def test_matching_remote_and_payload_still_require_manifest_binding(root):
    snapshot, payload = prepare_hub_snapshot(root, "dataset", "a" * 40)
    payload["README.md"] += b"tampered"
    with pytest.raises(ValueError, match="payload differs"):
        verify_hub_snapshot(snapshot, payload, payload, "b" * 40)


def test_manifest_identity_and_digest_are_checked(root):
    snapshot, payload = prepare_hub_snapshot(root, "dataset", "a" * 40)
    changed = snapshot.model_copy(update={"source_commit": "c" * 40})
    with pytest.raises(ValueError, match="reviewed manifest"):
        verify_hub_snapshot(changed, payload, payload, "b" * 40)
    changed = snapshot.model_copy(update={"content_digest": "sha256:" + "0" * 64})
    with pytest.raises(ValueError, match="content digest"):
        verify_hub_snapshot(changed, payload, payload, "b" * 40)
