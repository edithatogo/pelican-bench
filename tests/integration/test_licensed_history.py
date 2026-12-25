from __future__ import annotations

import hashlib
import runpy
from pathlib import Path

import pytest

from pelicanbench.io import read_json, write_json
from pelicanbench.source_rights import audit_sourced_artifacts

pytestmark = pytest.mark.integration
ROOT = Path(__file__).parents[2]


@pytest.fixture
def history(tmp_path, monkeypatch):
    # Zero-input project-original SVGs exercise the analyzer without redistributing
    # the external candidate artwork or pretending these are source-owner receipts.
    bundle = tmp_path / "data/candidates/licensed-history"
    bundle.mkdir(parents=True)
    source_id = "project-original-history-fixture"
    repository = "https://example.invalid/history-fixture"
    revision = "1" * 40
    files = []
    payloads = {"LICENSE": b"Project-original disposable test notice; no third-party content.\n"}
    for index in range(5):
        payloads[f"fixture-static-{index}.svg"] = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
            f'<rect x="{index}" y="4" width="20" height="20" fill="red"/></svg>'
        ).encode()
    payloads["fixture-animated.svg"] = (
        b'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
        b'<rect width="20" height="20"><animate attributeName="x" '
        b'from="0" to="10" dur="1s"/></rect></svg>'
    )
    for index, (name, payload) in enumerate(payloads.items()):
        (bundle / name).write_bytes(payload)
        upstream_path = name if name == "LICENSE" else f"svgs/{name}"
        files.append(
            {
                "local_path": name,
                "byte_length": len(payload),
                "sha256": "sha256:" + hashlib.sha256(payload).hexdigest(),
                "upstream_git_blob": hashlib.sha1(
                    b"blob " + str(len(payload)).encode() + b"\0" + payload,
                    usedforsecurity=False,
                ).hexdigest(),
                "upstream_revision": revision,
                "upstream_path": upstream_path,
                "url": f"{repository}/blob/{revision}/{upstream_path}",
                "publication_commit_time": None
                if name == "LICENSE"
                else (
                    "2026-08-02T15:17:56Z"
                    if index <= 4
                    else "2026-08-16T09:29:51Z"
                    if index == 5
                    else "2026-12-13T04:26:38Z"
                ),
            }
        )
    write_json(
        bundle / "manifest.json",
        {
            "schema_version": "1.0.0",
            "source_id": source_id,
            "license": "MIT",
            "admission_status": "pending-independent-review",
            "release_eligible": False,
            "retention_status": "repository-bytes",
            "files": files,
        },
    )
    sources = tmp_path / "data/sources"
    sources.mkdir()
    write_json(
        sources / "rights-ledger.json",
        {
            "schema_version": "1.0.0",
            "decisions": [
                {
                    "source_id": source_id,
                    "decision": "redistributable",
                    "artifact_class": "project-original disposable test SVGs",
                    "rationale": "Fixture-only permission; no external source is admitted.",
                }
            ],
        },
    )
    analyse = runpy.run_path(str(ROOT / "scripts/analyse_licensed_history.py"))[
        "analyse_licensed_history"
    ]
    monkeypatch.setitem(analyse.__globals__, "SOURCE_ID", source_id)
    monkeypatch.setitem(analyse.__globals__, "SOURCE_REPOSITORY", repository)
    monkeypatch.setitem(
        analyse.__globals__, "observe_qualification_environment", lambda _root: {"fixture": True}
    )
    return tmp_path, bundle, analyse


def test_original_fixture_inventory_retains_static_failure_without_empirical_admission(history):
    root, _bundle, analyse = history
    report = analyse(root)
    assert report["artifact_count"] == 6
    assert report["static_profile_accepted"] == 5
    rejected = [item for item in report["outcomes"] if not item["features"]["valid"]]
    assert [item["artifact"] for item in rejected] == ["fixture-animated.svg"]
    assert rejected[0]["features"]["render"] == {}
    assert {row["observed_at"] for row in report["observations"]} == {
        "2026-08-02T15:17:56Z",
        "2026-08-16T09:29:51Z",
        "2026-12-13T04:26:38Z",
    }
    assert all(row["model_revision"] is None for row in report["observations"])
    assert report["admission_status"] == "pending-independent-review"
    assert not report["release_eligible"] and not report["empirical_release_claim_permitted"]
    assert audit_sourced_artifacts(root).passed


def test_candidate_raw_bytes_require_real_ledger_clearance_before_analysis(history):
    root, _bundle, analyse = history
    write_json(
        root / "data/sources/rights-ledger.json",
        {
            "schema_version": "1.0.0",
            "decisions": [],
        },
    )
    audit = audit_sourced_artifacts(root)
    assert not audit.passed
    assert {item.code for item in audit.findings} == {"candidate-rights-unrecorded"}
    with pytest.raises(ValueError, match="recorded redistribution decision"):
        analyse(root)


@pytest.mark.parametrize(
    "change", ["changed-inventory", "missing-hash", "borrow-source", "removed-scope-pair"]
)
def test_analysis_enforces_the_ledger_inventory_scope(history, monkeypatch, change):
    root, bundle, analyse = history
    ledger_path = root / "data/sources/rights-ledger.json"
    ledger = read_json(ledger_path)
    decision = ledger["decisions"][0]
    decision.update(
        scope="exact-candidate-inventory",
        decision_receipt="benchmark/evidence/project-original-scope-fixture.json",
        candidate_inventory={
            "manifest_path": "data/candidates/licensed-history/manifest.json",
            "manifest_sha256": "sha256:"
            + hashlib.sha256((bundle / "manifest.json").read_bytes()).hexdigest(),
        },
    )
    manifest = read_json(bundle / "manifest.json")
    if change == "changed-inventory":
        # Even an individually valid, matching artifact cannot silently change the
        # approved source scope by rewriting its editable inventory alongside it.
        original = manifest["files"][1]
        (bundle / "additional.svg").write_bytes((bundle / original["local_path"]).read_bytes())
        revision = original["upstream_revision"]
        manifest["files"].append(
            original
            | {
                "local_path": "additional.svg",
                "upstream_path": "svgs/additional.svg",
                "url": f"https://example.invalid/history-fixture/blob/{revision}/svgs/additional.svg",
            }
        )
    elif change == "missing-hash":
        del decision["candidate_inventory"]["manifest_sha256"]
    elif change == "removed-scope-pair":
        del decision["scope"]
        del decision["candidate_inventory"]
    else:
        manifest["source_id"] = "other-fixture"
        ledger["decisions"].append({"source_id": "other-fixture", "decision": "redistributable"})
        monkeypatch.setitem(analyse.__globals__, "SOURCE_ID", "other-fixture")
    write_json(ledger_path, ledger)
    write_json(bundle / "manifest.json", manifest)
    with pytest.raises(ValueError):
        analyse(root)


def test_authorized_external_inventory_is_exactly_scoped_without_empirical_admission():
    bundle = ROOT / "data/candidates/licensed-history"
    manifest = read_json(bundle / "manifest.json")
    ledger = read_json(ROOT / "data/sources/rights-ledger.json")
    decision = next(row for row in ledger["decisions"] if row["source_id"] == manifest["source_id"])
    assert decision["scope"] == "exact-candidate-inventory"
    assert decision["candidate_inventory"] == {
        "manifest_path": "data/candidates/licensed-history/manifest.json",
        "manifest_sha256": "sha256:"
        + hashlib.sha256((bundle / "manifest.json").read_bytes()).hexdigest(),
    }
    assert manifest["retention_status"] == "repository-bytes"
    assert manifest["raw_artifact_bytes_retained"] is True
    assert manifest["current_source_ledger_decision"] == "redistributable"
    assert manifest["admission_status"] == "pending-independent-review"
    assert manifest["release_eligible"] is False
    assert manifest["empirical_release_claim_permitted"] is False
    assert sum(str(row["local_path"]).endswith(".svg") for row in manifest["files"]) == 6
    assert {path.name for path in bundle.iterdir()} == {
        "manifest.json",
        *(row["local_path"] for row in manifest["files"] if row["local_path"]),
    }
    readme = next(row for row in manifest["files"] if row["upstream_path"] == "README.md")
    assert readme["local_path"] is None and not (bundle / "README.md").exists()
    assert audit_sourced_artifacts(ROOT).passed


def test_metadata_only_inventory_still_cannot_claim_new_analysis(history):
    root, bundle, analyse = history
    manifest = read_json(bundle / "manifest.json")
    for row in manifest["files"]:
        (bundle / row["local_path"]).unlink()
        row["local_path"] = None
    manifest.update(
        retention_status="metadata-only",
        raw_artifact_bytes_retained=False,
        current_source_ledger_decision=None,
    )
    write_json(bundle / "manifest.json", manifest)
    assert manifest["retention_status"] == "metadata-only"
    assert manifest["raw_artifact_bytes_retained"] is False
    assert manifest["current_source_ledger_decision"] is None
    assert all(item["local_path"] is None for item in manifest["files"])
    assert {path.name for path in bundle.iterdir()} == {"manifest.json"}
    with pytest.raises(ValueError, match="metadata-only"):
        analyse(root)


@pytest.mark.parametrize("change", ["bytes", "license", "extra", "duplicate", "path", "admission"])
def test_history_source_integrity_and_admission_cannot_be_self_promoted(history, change):
    root, bundle, analyse = history
    manifest = read_json(bundle / "manifest.json")
    artifact = next(item for item in manifest["files"] if str(item["local_path"]).endswith(".svg"))
    if change == "bytes":
        (bundle / artifact["local_path"]).write_text("<svg/>")
    elif change == "license":
        (bundle / "LICENSE").unlink()
        manifest["files"] = [item for item in manifest["files"] if item["local_path"] != "LICENSE"]
    elif change == "extra":
        (bundle / "unlisted.svg").write_text("<svg/>")
    elif change == "duplicate":
        manifest["files"].append(artifact)
    elif change == "path":
        artifact["local_path"] = "../outside.svg"
    else:
        manifest["admission_status"] = "approved"
        manifest["release_eligible"] = True
    write_json(bundle / "manifest.json", manifest)
    with pytest.raises(ValueError):
        analyse(root)


def test_acceptance_preserves_missing_provenance_and_binds_every_artifact(history):
    root, bundle, analyse = history
    report = analyse(root)
    acceptance = report["acceptance"]
    rows = acceptance["artifacts"]
    inventory = {
        item["local_path"]: item
        for item in read_json(bundle / "manifest.json")["files"]
        if str(item["local_path"]).endswith(".svg")
    }
    assert {row["artifact"] for row in rows} == set(inventory)
    assert acceptance["eligible_temporal_observations"] == 0
    assert acceptance["excluded_temporal_observations"] == report["artifact_count"] == 6
    assert acceptance["temporal_estimate"] is None
    assert acceptance["temporal_interval"] is None
    assert acceptance["independent_operations_receipt"] is None
    for row, outcome in zip(rows, report["outcomes"], strict=True):
        item = inventory[row["artifact"]]
        assert row["artifact"] == outcome["artifact"]
        assert row["artifact_sha256"] == item["sha256"]
        assert row["upstream_revision"] == item["upstream_revision"]
        assert row["upstream_path"] == item["upstream_path"]
        assert row["publication_commit_time"] == item["publication_commit_time"]
        assert row["publisher_model_label"] == Path(row["artifact"]).stem
        assert all(value is None for value in row["generation_provenance"].values())
        assert all(value is None for value in row["calibrated_semantics"].values())
        assert row["temporal_eligible"] is False
        assert set(row["exclusions"]) >= {
            "generation-execution-provenance-not-supplied",
            "calibrated-semantic-annotations-not-supplied",
            "temporal-comparison-not-validated",
        }
        assert row["render_hash"] == outcome["features"]["render"].get("render_hash")
    rejected = next(row for row in rows if row["artifact"] == "fixture-animated.svg")
    assert rejected["render_hash"] is None
    assert "static-profile-rejected" in rejected["exclusions"]
    assert not report["release_eligible"] and not report["empirical_release_claim_permitted"]


@pytest.mark.parametrize("render", [{}, {"render_error": "fixture-render-failure"}])
def test_static_inspection_acceptance_does_not_imply_a_render(history, monkeypatch, render):
    root, _bundle, analyse = history
    monkeypatch.setitem(
        analyse.__globals__,
        "analyse_svg",
        lambda _svg: {"valid": True, "render": render},
    )
    report = analyse(root)
    assert report["static_profile_accepted"] == 6
    assert all(
        row["render_hash"] is None
        and "canonical-render-unavailable" in row["exclusions"]
        and not row["temporal_eligible"]
        for row in report["acceptance"]["artifacts"]
    )


def test_approved_inventory_replay_keeps_temporal_estimates_unidentified():
    analyse = runpy.run_path(str(ROOT / "scripts/analyse_licensed_history.py"))[
        "analyse_licensed_history"
    ]
    report = analyse(ROOT)
    prior = read_json(
        ROOT
        / "benchmark/evidence/requested-track-followup-2026-12-15"
        / "t05-authorized-history-analysis.json"
    )
    assert report["inventory_sha256"] == prior["inventory_sha256"]
    assert report["observations"] == prior["observations"]
    assert report["timeline"] == prior["timeline"]
    assert report["artifact_count"] == 6 and report["static_profile_accepted"] == 5
    acceptance = report["acceptance"]
    assert acceptance["eligible_temporal_observations"] == 0
    assert acceptance["temporal_estimate"] is None and acceptance["temporal_interval"] is None
    rejected = [
        row for row in acceptance["artifacts"] if "static-profile-rejected" in row["exclusions"]
    ]
    assert [row["artifact"] for row in rejected] == ["Qwen3.8-27B-UD-Q4_K_XL.svg"]
    assert rejected[0]["render_hash"] is None
