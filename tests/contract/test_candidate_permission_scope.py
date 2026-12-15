from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from pelicanbench.source_rights import audit_sourced_artifacts


def _write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


@pytest.fixture
def scoped_candidate(tmp_path):
    bundle = tmp_path / "data/candidates/scoped-fixture"
    bundle.mkdir(parents=True)
    payload = b'<svg xmlns="http://www.w3.org/2000/svg"><circle r="2"/></svg>'
    (bundle / "fixture.svg").write_bytes(payload)
    manifest = {
        "schema_version": "1.0.0",
        "source_id": "scoped-fixture",
        "retention_status": "repository-bytes",
        "files": [
            {
                "local_path": "fixture.svg",
                "byte_length": len(payload),
                "sha256": "sha256:" + hashlib.sha256(payload).hexdigest(),
            }
        ],
    }
    manifest_path = bundle / "manifest.json"
    _write(manifest_path, manifest)
    decision = {
        "source_id": "scoped-fixture",
        "decision": "redistributable",
        "scope": "exact-candidate-inventory",
        "decision_receipt": "benchmark/evidence/project-original-scope-fixture.json",
        "candidate_inventory": {
            "manifest_path": manifest_path.relative_to(tmp_path).as_posix(),
            "manifest_sha256": "sha256:" + hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        },
    }
    ledger = {
        "schema_version": "1.0.0",
        "decisions": [
            decision,
            {"source_id": "legacy-fixture", "decision": "redistributable"},
        ],
    }
    _write(tmp_path / "data/sources/rights-ledger.json", ledger)
    return tmp_path, bundle, manifest, ledger


def test_scoped_decision_accepts_only_its_bound_inventory(scoped_candidate):
    root, _bundle, _manifest, _ledger = scoped_candidate
    assert audit_sourced_artifacts(root).passed


@pytest.mark.parametrize(
    "change", ["additional-file", "changed-content", "borrow-source", "move-bundle", "delete"]
)
def test_scoped_decision_cannot_expand_or_relabel_inventory(scoped_candidate, change):
    root, bundle, manifest, _ledger = scoped_candidate
    if change == "additional-file":
        original = manifest["files"][0]
        (bundle / "additional.svg").write_bytes((bundle / "fixture.svg").read_bytes())
        manifest["files"].append(original | {"local_path": "additional.svg"})
    elif change == "changed-content":
        payload = b'<svg xmlns="http://www.w3.org/2000/svg"><rect width="3"/></svg>'
        (bundle / "fixture.svg").write_bytes(payload)
        manifest["files"][0].update(
            byte_length=len(payload), sha256="sha256:" + hashlib.sha256(payload).hexdigest()
        )
    elif change == "borrow-source":
        manifest["source_id"] = "legacy-fixture"
    elif change == "move-bundle":
        bundle.rename(bundle.with_name("moved"))
    else:
        for path in bundle.iterdir():
            path.unlink()
        bundle.rmdir()
    if change not in {"move-bundle", "delete"}:
        _write(bundle / "manifest.json", manifest)
    report = audit_sourced_artifacts(root)
    assert not report.passed
    assert {item.code for item in report.findings} == {"candidate-authorization-scope-mismatch"}


def test_scoped_inventory_hash_binds_exact_bytes_including_line_endings(scoped_candidate):
    root, bundle, _manifest, ledger = scoped_candidate
    path = bundle / "manifest.json"
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    # A CRLF inventory can itself be approved; reading must not normalize its hash.
    ledger["decisions"][0]["candidate_inventory"]["manifest_sha256"] = (
        "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
    )
    _write(root / "data/sources/rights-ledger.json", ledger)
    assert audit_sourced_artifacts(root).passed
    path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
    assert not audit_sourced_artifacts(root).passed


@pytest.mark.parametrize(
    "change",
    [
        "no-scope",
        "no-inventory",
        "no-hash",
        "wrong-hash-type",
        "wrong-hash-format",
        "unknown-scope",
        "non-redistributable",
        "absolute-path",
        "parent-path",
        "backslash-path",
        "non-manifest-path",
        "extra-inventory-field",
        "shared-path",
        "remove-scope-pair",
        "remove-scope-pair-with-other-content",
        "invalid-receipt-type",
        "escaping-receipt-path",
    ],
)
def test_partial_or_invalid_scope_bindings_fail_closed(scoped_candidate, change):
    root, _bundle, _manifest, ledger = scoped_candidate
    decision = ledger["decisions"][0]
    inventory = decision["candidate_inventory"]
    if change == "no-scope":
        del decision["scope"]
    elif change == "no-inventory":
        del decision["candidate_inventory"]
    elif change == "no-hash":
        del inventory["manifest_sha256"]
    elif change == "wrong-hash-type":
        inventory["manifest_sha256"] = False
    elif change == "wrong-hash-format":
        inventory["manifest_sha256"] = "not-a-digest"
    elif change == "unknown-scope":
        decision["scope"] = "all-artifacts"
    elif change == "non-redistributable":
        decision["decision"] = "link-only-until-review"
    elif change == "absolute-path":
        inventory["manifest_path"] = "/data/candidates/scoped-fixture/manifest.json"
    elif change == "parent-path":
        inventory["manifest_path"] = "data/candidates/../scoped-fixture/manifest.json"
    elif change == "backslash-path":
        inventory["manifest_path"] = "data/candidates/a\\b/manifest.json"
    elif change == "non-manifest-path":
        inventory["manifest_path"] = "data/candidates/scoped-fixture/fixture.svg"
    elif change == "extra-inventory-field":
        inventory["approved"] = True
    elif change == "shared-path":
        ledger["decisions"][1].update(scope=decision["scope"], candidate_inventory=inventory.copy())
    elif change.startswith("remove-scope-pair"):
        del decision["scope"]
        del decision["candidate_inventory"]
        if change.endswith("with-other-content"):
            path = root / "data/derived/outside-scope.jsonl"
            path.parent.mkdir()
            path.write_text(
                json.dumps(
                    {"source_id": "scoped-fixture", "raw_svg": "synthetic unapproved content"}
                )
                + "\n"
            )
    elif change == "invalid-receipt-type":
        decision["decision_receipt"] = None
    else:
        decision["decision_receipt"] = "../outside.json"
    _write(root / "data/sources/rights-ledger.json", ledger)
    with pytest.raises(ValueError, match=r"candidate.*scope"):
        audit_sourced_artifacts(root)


def test_scoped_permission_does_not_authorize_other_sourced_content(scoped_candidate):
    root, _bundle, _manifest, _ledger = scoped_candidate
    path = root / "data/derived/outside-scope.jsonl"
    path.parent.mkdir()
    path.write_text(
        json.dumps({"source_id": "scoped-fixture", "raw_svg": "unapproved source content"}) + "\n"
    )
    report = audit_sourced_artifacts(root)
    assert not report.passed
    assert {item.code for item in report.findings} == {"rights-use-incompatible"}


def test_existing_unscoped_decisions_keep_their_contract(scoped_candidate):
    root, bundle, manifest, ledger = scoped_candidate
    ledger["decisions"] = [ledger["decisions"][1]]
    manifest["source_id"] = "legacy-fixture"
    _write(root / "data/sources/rights-ledger.json", ledger)
    _write(bundle / "manifest.json", manifest)
    assert audit_sourced_artifacts(root).passed
