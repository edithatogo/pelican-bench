"""Admission refusals and repeatable private output, using synthetic data only."""

from __future__ import annotations

import runpy
from copy import deepcopy

import pytest

from pelicanbench.io import content_hash, file_hash, read_json, write_json, write_jsonl

pytestmark = pytest.mark.integration


@pytest.fixture
def prepared(root, tmp_path):
    helpers = runpy.run_path(str(root / "tests/integration/test_calibration_analysis.py"))
    study = helpers["study"].__wrapped__(root, tmp_path)
    run = runpy.run_path(str(root / "scripts/analyse_t07_calibration.py"))["run"]
    files = {
        "preparation_manifest": study["bundle_directory"] / "manifest.json",
        "returns": write_jsonl(tmp_path / "returns.jsonl", study["returns"]),
        "panel": write_json(tmp_path / "panel.json", study["panel"]),
        "canaries": write_json(tmp_path / "canaries.json", study["canary_manifest"]),
        "analysis_plan": write_json(
            tmp_path / "analysis-plan.json",
            {
                "schema_version": "pelicanbench.t07-analysis-plan.v1",
                "bootstrap_samples": 100,
                "crossed_bootstrap_draws": 19,
                "seed": 17,
                "maximum_absolute_shift": 0.05,
            },
        ),
    }
    plan = read_json(study["bundle_directory"] / "restricted/study-plan.json")
    manifest = {
        "schema_version": "pelicanbench.t07-input.v1",
        "evidence_context": "synthetic-validation",
        "decision": {"status": "synthetic-validation-only"},
        "protocol_sha256": plan["authority_bindings"]["protocol"]["sha256"],
        "governance_sha256": plan["authority_bindings"]["governance"]["sha256"],
        "files": {
            name: {
                "path": path.relative_to(tmp_path).as_posix(),
                "sha256": file_hash(path),
                "bytes": path.stat().st_size,
            }
            for name, path in files.items()
        },
    }
    manifest_path = write_json(tmp_path / "input.json", manifest)
    return run, study, manifest, manifest_path, tmp_path


def _execute(prepared, name="output"):
    run, _, manifest, path, directory = prepared
    write_json(path, manifest)
    return run(path, expected_manifest_hash=file_hash(path), output_directory=directory / name)


def test_private_replay_is_bound_reproducible_and_nonempirical(prepared):
    first = _execute(prepared)
    second = _execute(prepared, "second")
    assert first == second
    assert first["evidence_context"] == "synthetic-validation"
    assert not first["analysis_admission_verified"]
    assert not first["empirical_release_claim_permitted"]
    assert first["runtime"]["numpy"]
    assert first["environment_lock_hash"].startswith("sha256:")
    assert first["drift"]["status"] == "unavailable"
    payload = dict(first)
    digest = payload.pop("report_hash")
    assert content_hash(payload) == digest
    directory = prepared[-1] / "output"
    assert directory.stat().st_mode & 0o077 == 0
    assert (directory / "calibration-report.json").stat().st_mode & 0o077 == 0
    with pytest.raises(ValueError, match="already exists"):
        _execute(prepared)


def test_an_unreviewed_manifest_or_changed_returns_never_produces_output(prepared):
    run, _, manifest, path, directory = prepared
    with pytest.raises(ValueError, match="independently retained"):
        run(
            path, expected_manifest_hash="sha256:" + "0" * 64, output_directory=directory / "output"
        )
    (directory / manifest["files"]["returns"]["path"]).write_text("changed\n")
    with pytest.raises(ValueError, match="reviewed manifest"):
        _execute(prepared)
    assert not (directory / "output").exists()


def test_private_mode_is_refused_on_public_actions_before_reading_returns(prepared, monkeypatch):
    prepared[2]["evidence_context"] = "admitted-existing-observations"
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    (prepared[-1] / "returns.jsonl").unlink()
    with pytest.raises(ValueError, match="GitHub Actions"):
        _execute(prepared)


@pytest.mark.parametrize(
    "change", ["scope", "admission", "extra", "outside", "changed-bundle", "bad-plan"]
)
def test_missing_authority_identity_or_plan_fails_closed(prepared, change):
    _, study, manifest, _, directory = prepared
    if change == "scope":
        manifest["protocol_sha256"] = "sha256:" + "0" * 64
    elif change == "admission":
        manifest["evidence_context"] = "admitted-existing-observations"
        manifest["decision"] = {"status": "not-approved"}
    elif change == "extra":
        manifest["files"]["unknown"] = deepcopy(manifest["files"]["panel"])
    elif change == "outside":
        manifest["files"]["panel"]["path"] = "../panel.json"
    elif change == "changed-bundle":
        (study["bundle_directory"] / "restricted/study-plan.json").write_text("{}")
    else:
        path = write_json(directory / "analysis-plan.json", {"schema_version": "unsupported"})
        manifest["files"]["analysis_plan"].update(sha256=file_hash(path), bytes=path.stat().st_size)
    with pytest.raises((ValueError, KeyError)):
        _execute(prepared)
    assert not (directory / "output").exists()


def test_drift_uses_a_separately_bound_baseline_protocol(prepared, root, heritage):
    _, study, manifest, _, directory = prepared
    helper = runpy.run_path(str(root / "tests/integration/test_calibration_analysis.py"))[
        "_atomic_inputs"
    ]
    inputs = helper(study, heritage)
    for role in ("judge_observations", "atomic_outcomes", "atomic_tasks"):
        path = write_jsonl(directory / f"{role}.jsonl", inputs[role])
        manifest["files"][role] = {
            "path": path.name,
            "sha256": file_hash(path),
            "bytes": path.stat().st_size,
        }
    baseline = [
        {**row, "judge_revision": "fixture-v0", "score": 0.5}
        for row in inputs["judge_observations"]
    ]
    path = write_jsonl(directory / "baseline.jsonl", baseline)
    manifest["files"]["baseline_judges"] = {
        "path": path.name,
        "sha256": file_hash(path),
        "bytes": path.stat().st_size,
    }
    with pytest.raises(ValueError, match="separate baseline protocol"):
        _execute(prepared)
    manifest["baseline_protocol_sha256"] = "sha256:" + "0" * 64
    with pytest.raises(ValueError, match="protocol"):
        _execute(prepared)
    manifest["baseline_protocol_sha256"] = manifest["protocol_sha256"]
    report = _execute(prepared)
    assert report["drift"]["strata"][0]["panel"]["status"] == "unavailable"
    assert not report["empirical_release_claim_permitted"]
