from __future__ import annotations

import json
import runpy
import shutil
from pathlib import Path

import pytest

from pelicanbench.io import read_json, write_json
from pelicanbench.source_rights import audit_sourced_artifacts

pytestmark = pytest.mark.integration
ROOT = Path(__file__).parents[2]


@pytest.fixture
def history(tmp_path, monkeypatch):
    bundle = tmp_path / "data/candidates/licensed-history"
    shutil.copytree(ROOT / "data/candidates/licensed-history", bundle)
    sources = tmp_path / "data/sources"
    sources.mkdir()
    shutil.copyfile(ROOT / "data/sources/rights-ledger.json", sources / "rights-ledger.json")
    analyse = runpy.run_path(str(ROOT / "scripts/analyse_licensed_history.py"))[
        "analyse_licensed_history"
    ]
    monkeypatch.setitem(
        analyse.__globals__, "observe_qualification_environment", lambda _root: {"fixture": True}
    )
    return tmp_path, bundle, analyse


def test_real_external_inventory_retains_static_failure_and_does_not_claim_admission(history):
    root, _bundle, analyse = history
    report = analyse(root)
    assert report["artifact_count"] == 6
    assert report["static_profile_accepted"] == 5
    rejected = [item for item in report["outcomes"] if not item["features"]["valid"]]
    assert [item["artifact"] for item in rejected] == ["Qwen3.8-27B-UD-Q4_K_XL.svg"]
    assert rejected[0]["features"]["render"] == {}
    assert {row["observed_at"] for row in report["observations"]} == {
        "2026-08-02T15:17:56Z",
        "2026-08-16T09:29:51Z",
        "2026-12-13T04:26:38Z",
    }
    assert all(row["model_revision"] is None for row in report["observations"])
    assert report["admission_status"] == "pending-independent-review"
    assert not report["release_eligible"] and not report["empirical_release_claim_permitted"]
    # Moving candidate observations into the admitted corpus does not grant permission.
    destination = root / "data/derived/history.jsonl"
    destination.parent.mkdir()
    destination.write_text("\n".join(json.dumps(row) for row in report["observations"]) + "\n")
    audit = audit_sourced_artifacts(root)
    assert not audit.passed
    assert {item.code for item in audit.findings} == {"unregistered-source"}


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
