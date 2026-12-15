"""Bibliographic evidence must be bound, complete and narrower than acceptance."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from pelicanbench.io import content_hash
from pelicanbench.publication_references import build_reference_sidecar

pytestmark = pytest.mark.unit


def fixture(tmp_path: Path, *, available: bool = True) -> tuple[list[dict], dict]:
    csl = [{"id": "example", "title": "Catalog label", "URL": "https://example.org/source"}]
    observation = {
        "schema_version": "pelicanbench.primary-reference-observation.v1",
        "source_id": "example",
        "reference_url": csl[0]["URL"],
        "verification_url": csl[0]["URL"],
        "retrieved_at": "2026-12-15T11:10:00Z",
        "status": "retrieved" if available else "unavailable",
        "provider": "primary-web-page",
        "http_status": 200 if available else None,
        "observed_title": "Primary source title" if available else None,
        "observed_creator": "Example author" if available else None,
        "observed_published_on": None,
        "revision": None,
        "notes": ["Catalog label is not the source's verbatim title."],
        "human_review_performed": False,
        "scientific_claims_verified": False,
        "redistribution_decision": False,
    }
    path = tmp_path / "publications/arxiv/reference-evidence/example.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(observation), encoding="utf-8")
    packet = {
        "schema_version": "pelicanbench.reference-evidence.v1",
        "scope": "bibliographic-identity-and-metadata-only",
        "bindings": [
            {
                "source_id": "example",
                "csl_sha256": content_hash(csl[0]),
                "evidence_path": path.relative_to(tmp_path).as_posix(),
                "evidence_sha256": content_hash(path.read_bytes()),
            }
        ],
    }
    return csl, packet


def test_primary_metadata_is_retained_without_promoting_a_review(tmp_path: Path):
    csl, packet = fixture(tmp_path)
    result = build_reference_sidecar(tmp_path, csl, packet)
    record = result["references"]["example"]
    assert result["schema_version"] == "sourceright.verification.v1"
    assert record["review_status"] == "queued"
    assert record["review_decisions"] == []
    assert record["provider_candidates"][0]["data"]["title"] == "Primary source title"
    assert record["provider_candidates"][0]["data"]["human_review_performed"] is False
    assert record["provider_candidates"][0]["data"]["scientific_claims_verified"] is False
    assert record["provider_candidates"][0]["data"]["redistribution_decision"] is False
    assert "http_status" not in record["provider_candidates"][0]["data"]
    assert record["conflicts"][0]["field"] == "title"
    assert csl[0]["title"] == "Catalog label"


def test_unavailable_source_is_explicit_and_has_no_provider_candidate(tmp_path: Path):
    csl, packet = fixture(tmp_path, available=False)
    record = build_reference_sidecar(tmp_path, csl, packet)["references"]["example"]
    assert record["review_status"] == "unresolved"
    assert record["provider_candidates"] == []
    assert "unavailable" in record["extraction"]["original_text"]


@pytest.mark.parametrize("change", ["title", "URL", "issued", "note"])
def test_canonical_reference_changes_invalidate_the_bound_evidence(tmp_path: Path, change: str):
    csl, packet = fixture(tmp_path)
    csl[0][change] = "changed"
    with pytest.raises(ValueError, match="stale canonical"):
        build_reference_sidecar(tmp_path, csl, packet)


@pytest.mark.parametrize("change", ["missing", "duplicate", "unknown", "duplicate-csl"])
def test_missing_duplicate_and_unknown_bindings_fail_closed(tmp_path: Path, change: str):
    csl, packet = fixture(tmp_path)
    if change == "missing":
        packet["bindings"] = []
    elif change == "duplicate":
        packet["bindings"].append(copy.deepcopy(packet["bindings"][0]))
    elif change == "duplicate-csl":
        csl.append(copy.deepcopy(csl[0]))
    else:
        packet["bindings"][0]["source_id"] = "unknown"
    with pytest.raises(ValueError):
        build_reference_sidecar(tmp_path, csl, packet)


@pytest.mark.parametrize("change", ["bytes", "path", "symlink", "too-large"])
def test_evidence_bytes_and_repository_boundary_are_checked(tmp_path: Path, change: str):
    csl, packet = fixture(tmp_path)
    binding = packet["bindings"][0]
    path = tmp_path / binding["evidence_path"]
    if change == "bytes":
        path.write_text("{}")
    elif change == "path":
        binding["evidence_path"] = "../../outside.json"
    elif change == "symlink":
        outside = tmp_path / "outside.json"
        path.rename(outside)
        path.symlink_to(outside)
    else:
        path.write_bytes(b" " * 65537)
    with pytest.raises(ValueError):
        build_reference_sidecar(tmp_path, csl, packet)


@pytest.mark.parametrize("change", ["source_id", "reference_url", "timestamp", "human", "status"])
def test_observation_cannot_claim_unbound_or_unperformed_review(tmp_path: Path, change: str):
    csl, packet = fixture(tmp_path)
    binding = packet["bindings"][0]
    path = tmp_path / binding["evidence_path"]
    observed = json.loads(path.read_text())
    if change == "source_id":
        observed["source_id"] = "someone-else"
    elif change == "reference_url":
        observed["reference_url"] = "https://example.org/different"
    elif change == "timestamp":
        observed["retrieved_at"] = "2026-12-15T11:10:00"
    elif change == "human":
        observed["human_review_performed"] = True
    else:
        observed["status"] = "unavailable"
    path.write_text(json.dumps(observed))
    binding["evidence_sha256"] = content_hash(path.read_bytes())
    with pytest.raises(ValueError):
        build_reference_sidecar(tmp_path, csl, packet)
