from __future__ import annotations

import json
from pathlib import Path

import pytest
from test_release_packaging import _comparison_evidence

from pelicanbench.io import file_hash, write_json
from pelicanbench.release_packaging import compare_clean_clone_receipts


def _rebind_manifest(receipt: Path, value: dict) -> None:
    manifest = receipt.with_name(receipt.name + ".replay") / "run-manifest.json"
    write_json(
        manifest,
        {"result_hash": value["replay_result_hash"], "artifacts": value["replay_artifacts"]},
    )
    value["replay_manifest_sha256"] = file_hash(manifest)
    write_json(receipt, value)


def test_packaged_receipt_name_preserves_its_original_replay_reference(tmp_path: Path, monkeypatch):
    paths = _comparison_evidence(tmp_path, monkeypatch)
    renamed = tmp_path / "clean-clone-receipt.json"
    paths[0].rename(renamed)
    report = compare_clean_clone_receipts(tmp_path, [renamed, paths[1]])
    assert report["passed"]
    assert report["replay_artifacts_verified"]


@pytest.mark.parametrize("mutation", ["changed", "missing", "outside-symlink"])
def test_replay_comparison_checks_retained_artifact_bytes(tmp_path: Path, monkeypatch, mutation):
    paths = _comparison_evidence(tmp_path, monkeypatch)
    assert compare_clean_clone_receipts(tmp_path, paths)["passed"]
    artifact = paths[1].with_name(paths[1].name + ".replay") / "fixture.svg"
    if mutation == "changed":
        artifact.write_text("<SVG/>\n", encoding="utf-8")  # Same size, different digest.
    elif mutation == "missing":
        artifact.unlink()
    else:
        outside = tmp_path / "outside.svg"
        outside.write_bytes(artifact.read_bytes())
        artifact.unlink()
        artifact.symlink_to(outside)
    with pytest.raises(ValueError, match="replay artifact"):
        compare_clean_clone_receipts(tmp_path, paths)


@pytest.mark.parametrize(
    "mutation",
    ["hash", "missing", "different-result", "different-artifacts", "nonobject", "oversized"],
)
def test_replay_manifest_is_retained_and_bound_to_receipt(tmp_path: Path, monkeypatch, mutation):
    paths = _comparison_evidence(tmp_path, monkeypatch)
    value = json.loads(paths[1].read_text())
    manifest = paths[1].with_name(paths[1].name + ".replay") / "run-manifest.json"
    if mutation == "hash":
        value["replay_manifest_sha256"] = "sha256:" + "0" * 64
    elif mutation == "missing":
        manifest.unlink()
    elif mutation == "oversized":
        with manifest.open("wb") as stream:
            stream.truncate(8 * 1024 * 1024 + 1)
    else:
        payload = json.loads(manifest.read_text())
        if mutation == "different-result":
            payload["result_hash"] = "sha256:" + "0" * 64
        elif mutation == "different-artifacts":
            payload["artifacts"] = []
        else:
            payload = []
        write_json(manifest, payload)
        value["replay_manifest_sha256"] = file_hash(manifest)
    write_json(paths[1], value)
    with pytest.raises(ValueError, match="replay manifest"):
        compare_clean_clone_receipts(tmp_path, paths)


@pytest.mark.parametrize(
    "relative",
    [
        "../outside.svg",
        "/absolute.svg",
        "nested/../../outside.svg",
        "./fixture.svg",
        "a//b.svg",
        "a\\b.svg",
    ],
)
def test_replay_artifacts_require_canonical_relative_paths(tmp_path: Path, monkeypatch, relative):
    paths = _comparison_evidence(tmp_path, monkeypatch)
    value = json.loads(paths[1].read_text())
    value["replay_artifacts"][0]["path"] = relative
    _rebind_manifest(paths[1], value)
    with pytest.raises(ValueError, match="replay artifact path"):
        compare_clean_clone_receipts(tmp_path, paths)


@pytest.mark.parametrize(
    "mutation", ["directory", "directory-symlink", "duplicate", "count", "bytes"]
)
def test_replay_boundaries_and_work_budgets(tmp_path: Path, monkeypatch, mutation):
    paths = _comparison_evidence(tmp_path, monkeypatch)
    value = json.loads(paths[1].read_text())
    if mutation == "directory":
        value["replay_directory"] = "../outside"
    elif mutation == "directory-symlink":
        replay = paths[1].with_name(paths[1].name + ".replay")
        moved = tmp_path / "moved"
        replay.rename(moved)
        replay.symlink_to(moved, target_is_directory=True)
    elif mutation == "duplicate":
        value["replay_artifacts"].append(value["replay_artifacts"][0])
        _rebind_manifest(paths[1], value)
    elif mutation == "count":
        value["replay_artifacts"] *= 1_001
        _rebind_manifest(paths[1], value)
    else:
        value["replay_artifacts"][0]["bytes"] = 256 * 1024 * 1024 + 1
        _rebind_manifest(paths[1], value)
    write_json(paths[1], value)
    with pytest.raises(ValueError, match="replay"):
        compare_clean_clone_receipts(tmp_path, paths)
