from __future__ import annotations

import json
import os
import stat
import subprocess
from pathlib import Path
from typing import Any

import pytest

from pelicanbench.io import content_hash, file_hash, write_json
from pelicanbench.protocol import write_study_protocol_lock
from pelicanbench.qualification_readiness import (
    build_qualification_readiness,
    observe_qualification_environment,
)

pytestmark = pytest.mark.unit
ROOT = Path(__file__).parents[2]
DAY = "2026-12-15"
MODEL = "openai/gpt-5.6-terra"


def _git(root: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def _working_tree_snapshot(project: Path) -> dict[str, tuple[str, str]]:
    snapshot: dict[str, tuple[str, str]] = {}
    for parent, directories, files in project.walk(follow_symlinks=False):
        if parent == project:
            # Git's private housekeeping is outside the application's no-write contract.
            directories[:] = [name for name in directories if name != ".git"]
            files = [name for name in files if name != ".git"]
        for name in sorted([*directories, *files]):
            path = parent / name
            relative = path.relative_to(project).as_posix()
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                # Path.readlink() normalizes spelling that this snapshot must preserve.
                snapshot[relative] = ("symlink", os.readlink(path))  # ruff: ignore[os-readlink]
            elif stat.S_ISDIR(mode):
                snapshot[relative] = ("directory", "")
            elif stat.S_ISREG(mode):
                snapshot[relative] = ("file", file_hash(path))
            else:
                snapshot[relative] = ("special", str(mode))
    return snapshot


@pytest.fixture
def project(tmp_path: Path) -> Path:
    paths = (
        "benchmark/models/prospective-panel.json",
        "benchmark/tasks/v1-candidate-canary.jsonl",
        "benchmark/tasks/v1-candidate-design.json",
        "benchmark/tasks/v1-candidate-commitment.json",
        "benchmark/tasks/v1-candidate.jsonl",
        "hf/runtime-profiles.json",
        "pyproject.toml",
        "uv.lock",
    )
    for relative in paths:
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((ROOT / relative).read_bytes())
    profiles_path = tmp_path / "hf/runtime-profiles.json"
    profiles = json.loads(profiles_path.read_text())
    profile = profiles["profiles"][1]
    profile["model_ids"] = [MODEL]
    profile["profile_id"] = "explicit-canary-profile"
    profile["max_tokens"] = 12_000
    profiles["profiles"] = [profile]
    write_json(profiles_path, profiles)
    protocol = tmp_path / "benchmark/protocol"
    protocol.mkdir(parents=True)
    (protocol / "amendments.jsonl").write_text("")
    write_json(
        protocol / "lock-spec.json",
        {
            "schema_version": "1.0.0",
            "protocol_revision": "test-readiness-protocol",
            "candidate_release": "PB-2026.08-v1-candidate",
            "candidate_commitment_path": "benchmark/tasks/v1-candidate-commitment.json",
            "amendments_path": "benchmark/protocol/amendments.jsonl",
            "files": list(paths),
        },
    )
    write_study_protocol_lock(tmp_path, protocol / "v1-study-lock.json")
    (tmp_path / ".gitignore").write_text("artifacts/\n")
    _git(tmp_path, "init", "--quiet")
    _git(tmp_path, "config", "user.name", "Readiness fixture")
    _git(tmp_path, "config", "user.email", "fixture@example.invalid")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "--quiet", "-m", "Synthetic readiness inputs")
    return tmp_path


def _evidence(project: Path, name: str, payload: dict[str, Any]) -> dict[str, Any]:
    path = project / "artifacts" / name
    write_json(path, payload)
    return {
        "path": path.relative_to(project).as_posix(),
        "sha256": file_hash(path),
        "bytes": path.stat().st_size,
    }


def _configuration(project: Path, *, local: bool = False) -> dict[str, Any]:
    environment = observe_qualification_environment(project)
    model: dict[str, Any] = {
        "base_url": "http://127.0.0.1:8080/v1" if local else "https://provider.example/v1",
        "model_revision": "reviewed-revision-2026-12-15",
        "local_zero_cost": local,
    }
    identity = {
        "model_id": MODEL,
        "model_revision": model["model_revision"],
        "base_url": model["base_url"],
    }
    model["terms_evidence"] = _evidence(
        project,
        "terms.json",
        identity
        | {
            "reviewer": "synthetic-reviewer",
            "reviewed_on": DAY,
            "source": "https://provider.example/terms",
            "redistribution_permitted": True,
        },
    )
    if not local:
        model["price_evidence"] = _evidence(
            project,
            "price.json",
            identity
            | {
                "currency": "USD",
                "input_per_million": 1.0,
                "output_per_million": 2.0,
                "request_fee": 0.0,
                "effective_at": DAY,
                "valid_through": DAY,
                "source": "https://provider.example/pricing",
            },
        )
    return {
        "benchmark_commit": _git(project, "rev-parse", "HEAD"),
        "environment_digest": content_hash(environment),
        "environment_evidence": _evidence(project, "runtime-environment.json", environment),
        "models": {MODEL: model},
    }


def _authorize(project: Path, config: dict[str, Any], **overrides: Any) -> None:
    model = config["models"][MODEL]
    report = build_qualification_readiness(
        project, configuration=config, model_id=MODEL, checked_on=DAY
    )
    authorization = {
        "purpose": "svg-canary",
        "approved": True,
        "reviewer": "synthetic-reviewer",
        "valid_on": DAY,
        "scope_hash": report["models"][0]["scope_hash"],
        "maximum_requests": 9,
        "maximum_generated_tokens": 108_000,
        "input_tokens_per_request": 500,
        "currency": "USD",
        "maximum_cost": 0.0 if model["local_zero_cost"] else 1.0,
        "local_zero_cost": model["local_zero_cost"],
    }
    authorization.update(overrides)
    model["authorization_evidence"] = _evidence(project, "authorization.json", authorization)


def test_no_configuration_reports_all_registered_candidates_without_execution(
    project: Path,
) -> None:
    before = _working_tree_snapshot(project)
    report = build_qualification_readiness(project, checked_on=DAY)
    assert report["ready"] is False
    assert report["executed_cells"] == 0
    assert report["evidence_level"] == "E2"
    assert report["production_eligible"] is False
    assert len(report["models"]) == 7
    assert all(
        item["registered_cells"] == item["maximum_requests"] == 9 for item in report["models"]
    )
    model = next(item for item in report["models"] if item["model_id"] == MODEL)
    assert model["maximum_generated_tokens"] == 108_000
    assert "endpoint-missing" in model["blockers"]
    assert "model-revision-missing" in model["blockers"]
    missing = next(item for item in report["models"] if item["model_id"] != MODEL)
    assert missing["profile"] is None
    assert missing["maximum_generated_tokens"] is None
    assert "runtime-profile-missing" in missing["blockers"]
    after = _working_tree_snapshot(project)
    changes = {
        "added": sorted(after.keys() - before.keys()),
        "removed": sorted(before.keys() - after.keys()),
        "modified": sorted(
            key for key in before.keys() & after.keys() if before[key] != after[key]
        ),
    }
    diagnostic = "; ".join(
        f"{kind} ({len(paths)}): {paths[:10]}" for kind, paths in changes.items()
    )
    assert not any(changes.values()), diagnostic


def test_working_tree_snapshot_preserves_application_entries_and_symlink_targets(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project"
    (project / ".git").mkdir(parents=True)
    (project / ".gitignore").write_text("artifacts/\n")
    (project / "artifacts/empty").mkdir(parents=True)
    output = project / "artifacts/result.json"
    output.write_text('{"state":"original"}')
    (project / "untracked.txt").write_text("retain this file")
    (project / "nested/.git").mkdir(parents=True)
    (project / "nested/.git/marker").write_text("only the root Git directory is excluded")
    external = tmp_path / "external"
    external.mkdir()
    external_file = external / "outside.txt"
    external_file.write_text("do not traverse")
    link = project / "external-link"
    link.symlink_to(external, target_is_directory=True)
    (project / "dangling-link").symlink_to("./missing-target")
    before = _working_tree_snapshot(project)
    assert set(before) == {
        ".gitignore",
        "artifacts",
        "artifacts/empty",
        "artifacts/result.json",
        "untracked.txt",
        "nested",
        "nested/.git",
        "nested/.git/marker",
        "external-link",
        "dangling-link",
    }
    assert before["artifacts/empty"] == ("directory", "")
    assert before["external-link"] == ("symlink", str(external))
    assert before["dangling-link"] == ("symlink", "./missing-target")
    (project / ".git/temporary-metadata").write_text("not application output")
    external_file.write_text("external mutation must not be followed")
    assert _working_tree_snapshot(project) == before
    output.write_text('{"state":"changed"}')
    after = _working_tree_snapshot(project)
    assert after.keys() == before.keys()
    assert after["artifacts/result.json"] != before["artifacts/result.json"]
    link.unlink()
    link.symlink_to("missing-target")
    assert _working_tree_snapshot(project)["external-link"] == ("symlink", "missing-target")


def test_supplied_scoped_evidence_and_current_environment_enable_only_technical_handoff(
    project: Path,
) -> None:
    config = _configuration(project)
    _authorize(project, config)
    report = build_qualification_readiness(
        project, configuration=config, model_id=MODEL, checked_on=DAY
    )
    item = report["models"][0]
    assert report["ready"] is True
    assert item["blockers"] == []
    assert item["profile"]["profile_id"] == "explicit-canary-profile"
    assert item["cost"]["estimated_cost"] == pytest.approx(0.2205)
    assert item["cost"]["estimated_cost_with_reserve"] == pytest.approx(0.253575)
    assert item["cost"]["spend_cap_enforced"] is False
    assert report["production_eligible"] is False
    assert report["empirical_release_claim_permitted"] is False
    assert report["executed_cells"] == 0
    assert report == build_qualification_readiness(
        project, configuration=config, model_id=MODEL, checked_on=DAY
    )


@pytest.mark.parametrize(
    "endpoint",
    ["http://127.0.0.1:8080/v1", "http://localhost:8080/v1", "http://[::1]:8080/v1"],
)
def test_explicit_local_zero_cost_authority_does_not_require_provider_price(
    project: Path, endpoint: str
) -> None:
    config = _configuration(project, local=True)
    config["models"][MODEL]["base_url"] = endpoint
    _replace_evidence(project, config, "terms", base_url=endpoint)
    _authorize(project, config)
    report = build_qualification_readiness(
        project, configuration=config, model_id=MODEL, checked_on=DAY
    )
    assert report["ready"] is True
    assert report["models"][0]["cost"]["mode"] == "local-zero-cost-attestation"


def _selected_report(project: Path, config: dict[str, Any]) -> dict[str, Any]:
    return build_qualification_readiness(
        project, configuration=config, model_id=MODEL, checked_on=DAY
    )["models"][0]


def _replace_evidence(project: Path, config: dict[str, Any], name: str, **changes: Any) -> None:
    reference = config["models"][MODEL][name + "_evidence"]
    payload = json.loads((project / reference["path"]).read_text())
    payload.update(changes)
    config["models"][MODEL][name + "_evidence"] = _evidence(project, name + ".json", payload)


def test_only_explicitly_named_credential_presence_is_reported(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    secret = "secret-value-must-not-appear-in-readiness-output"
    monkeypatch.setenv("PB_READINESS_TEST_KEY", secret)
    config = _configuration(project)
    _authorize(project, config)
    unchecked = _selected_report(project, config)
    assert unchecked["credential_checked"] is False
    assert unchecked["credential_present"] is None
    config["models"][MODEL]["api_key_environment"] = "PB_READINESS_TEST_KEY"
    _authorize(project, config)
    present = _selected_report(project, config)
    assert present["ready"] is True
    assert present["credential_present"] is True
    assert secret not in json.dumps(present)
    monkeypatch.delenv("PB_READINESS_TEST_KEY")
    absent = _selected_report(project, config)
    assert absent["ready"] is False
    assert absent["credential_present"] is False
    assert "credential-unavailable" in absent["blockers"]


def test_self_attested_or_changed_environment_cannot_clear_readiness(project: Path) -> None:
    config = _configuration(project)
    _authorize(project, config)
    reference = config.pop("environment_evidence")
    assert "environment-self-attested" in _selected_report(project, config)["blockers"]
    snapshot = json.loads((project / reference["path"]).read_text())
    snapshot["python"] = "0.0.0"
    config["environment_evidence"] = _evidence(project, "other-runtime.json", snapshot)
    config["environment_digest"] = content_hash(snapshot)
    report = _selected_report(project, config)
    assert report["ready"] is False
    assert "environment-evidence-does-not-match-runtime" in report["blockers"]


def test_wrong_commit_or_modified_checkout_is_not_ready(project: Path) -> None:
    config = _configuration(project)
    _authorize(project, config)
    original = config["benchmark_commit"]
    config["benchmark_commit"] = "0" * 40
    assert "benchmark-commit-mismatch" in _selected_report(project, config)["blockers"]
    config["benchmark_commit"] = original
    path = project / "pyproject.toml"
    path.write_text(path.read_text() + "\n# uncommitted change\n")
    report = _selected_report(project, config)
    assert "checkout-has-uncommitted-changes" in report["blockers"]
    assert "protocol-verification-failed" in report["blockers"]


def test_assume_unchanged_does_not_hide_modified_bound_source_bytes(project: Path) -> None:
    config = _configuration(project)
    _authorize(project, config)
    _git(project, "update-index", "--assume-unchanged", "pyproject.toml")
    path = project / "pyproject.toml"
    path.write_text(path.read_text() + "\n# hidden working-tree change\n")
    assert _git(project, "status", "--porcelain") == ""
    report = _selected_report(project, config)
    assert "source-input-does-not-match-commit:pyproject.toml" in report["blockers"]


@pytest.mark.parametrize(
    ("name", "changes", "blocker"),
    [
        ("terms", {"redistribution_permitted": "true"}, "terms-review-scope-or-date-invalid"),
        ("terms", {"model_revision": "another-revision"}, "terms-review-scope-or-date-invalid"),
        ("terms", {"reviewed_on": "2026-12-14"}, "terms-review-scope-or-date-invalid"),
        ("price", {"valid_through": "2026-12-14"}, "price-not-current-for-checked-date"),
        ("price", {"input_per_million": -1}, "price-scope-or-values-invalid"),
        ("price", {"input_per_million": True}, "price-scope-or-values-invalid"),
        ("price", {"input_per_million": 10**400}, "price-scope-or-values-invalid"),
        ("price", {"output_per_million": 1e308}, "price-estimate-not-finite"),
        ("authorization", {"approved": "true"}, "authorization-scope-or-date-invalid"),
        ("authorization", {"maximum_requests": 10}, "authorization-scope-or-date-invalid"),
        ("authorization", {"valid_on": "2026-12-14"}, "authorization-scope-or-date-invalid"),
        (
            "authorization",
            {"scope_hash": "sha256:" + "f" * 64},
            "authorization-scope-or-date-invalid",
        ),
        ("authorization", {"maximum_cost": 0.01}, "authorization-budget-below-estimate"),
        ("authorization", {"maximum_cost": 10**400}, "authorization-budget-invalid"),
        ("authorization", {"currency": "AUD"}, "authorization-price-currency-mismatch"),
    ],
)
def test_evidence_scope_dates_booleans_and_costs_fail_closed(
    project: Path, name: str, changes: dict[str, Any], blocker: str
) -> None:
    config = _configuration(project)
    _authorize(project, config)
    _replace_evidence(project, config, name, **changes)
    report = _selected_report(project, config)
    assert report["ready"] is False
    assert blocker in report["blockers"]
    json.dumps(report, allow_nan=False)


@pytest.mark.parametrize(
    "mutation", ["missing", "changed", "symlink", "escape", "huge", "duplicate", "nonfinite"]
)
def test_evidence_bytes_and_paths_are_verified(project: Path, mutation: str) -> None:
    config = _configuration(project)
    _authorize(project, config)
    model = config["models"][MODEL]
    reference = model["terms_evidence"]
    path = project / reference["path"]
    if mutation == "missing":
        path.unlink()
    elif mutation == "changed":
        path.write_text(path.read_text() + "\n")
    elif mutation == "symlink":
        target = path.with_name("other-terms.json")
        path.rename(target)
        path.symlink_to(target.name)
    elif mutation == "escape":
        reference["path"] = "../terms.json"
    elif mutation == "huge":
        path.write_text(" " * 1_048_577)
        reference.update(sha256=file_hash(path), bytes=path.stat().st_size)
    else:
        path.write_text(
            '{"approved":true,"approved":false}' if mutation == "duplicate" else '{"cost":NaN}'
        )
        reference.update(sha256=file_hash(path), bytes=path.stat().st_size)
    report = _selected_report(project, config)
    assert report["ready"] is False
    assert "terms-evidence-invalid" in report["blockers"]


def test_approval_does_not_reauthorize_changed_profile_or_price(project: Path) -> None:
    config = _configuration(project)
    _authorize(project, config)
    original = _selected_report(project, config)["scope_hash"]
    _replace_evidence(project, config, "price", request_fee=0.01)
    report = _selected_report(project, config)
    assert report["scope_hash"] != original
    assert "authorization-scope-or-date-invalid" in report["blockers"]


@pytest.mark.parametrize("url", ["https://provider.example/v1", "http://127.0.0.1.example/v1"])
def test_local_zero_cost_is_not_inferred_for_remote_endpoints(project: Path, url: str) -> None:
    config = _configuration(project, local=True)
    config["models"][MODEL]["base_url"] = url
    _authorize(project, config)
    assert (
        "local-zero-cost-requires-loopback-endpoint"
        in _selected_report(project, config)["blockers"]
    )


def test_embedded_endpoint_secret_and_unknown_config_values_are_not_reported(project: Path) -> None:
    secret = "secret-value-never-report"
    config = _configuration(project)
    config["models"][MODEL]["base_url"] = "https://provider.example/v1?api_key=" + secret
    report = _selected_report(project, config)
    assert "endpoint-invalid" in report["blockers"]
    assert report["base_url"] is None
    assert secret not in json.dumps(report)
    config["models"][MODEL]["api_key"] = secret
    with pytest.raises(ValueError) as raised:
        _selected_report(project, config)
    assert secret not in str(raised.value)


@pytest.mark.parametrize("bad_config", [True, [], "secret-value-never-report"])
def test_configuration_must_be_a_json_object(project: Path, bad_config: Any) -> None:
    with pytest.raises(ValueError, match="configuration"):
        build_qualification_readiness(project, configuration=bad_config, checked_on=DAY)


@pytest.mark.parametrize(
    "configuration",
    [
        {"api_key": "secret-value-never-report"},
        {"models": ["secret-value-never-report"]},
        {"models": {MODEL: "secret-value-never-report"}},
        {"models": {f"unregistered-model-{index}": {} for index in range(101)}},
    ],
)
def test_configuration_rejects_malformed_or_unbounded_model_mappings_without_echoing_values(
    project: Path, configuration: dict[str, Any]
) -> None:
    with pytest.raises(ValueError, match="configuration") as raised:
        build_qualification_readiness(project, configuration=configuration, checked_on=DAY)
    assert "secret-value-never-report" not in str(raised.value)


@pytest.mark.parametrize(
    ("field", "value", "blocker"),
    [
        ("environment_digest", False, "environment-digest-invalid"),
        ("environment_digest", "sha256:incomplete", "environment-digest-invalid"),
        ("benchmark_commit", 42, "benchmark-commit-invalid"),
        ("benchmark_commit", "main", "benchmark-commit-invalid"),
    ],
)
def test_environment_and_commit_bindings_require_immutable_digest_syntax(
    project: Path, field: str, value: object, blocker: str
) -> None:
    config = _configuration(project)
    _authorize(project, config)
    config[field] = value
    report = _selected_report(project, config)
    assert report["ready"] is False
    assert blocker in report["blockers"]


@pytest.mark.parametrize("mutation", ["scalar", "extra-field", "array", "backslash", "escape"])
def test_terms_require_a_closed_reference_to_an_in_root_json_object(
    project: Path, mutation: str, tmp_path: Path
) -> None:
    config = _configuration(project)
    _authorize(project, config)
    model = config["models"][MODEL]
    reference = model["terms_evidence"]
    path = project / reference["path"]
    secret = "secret-value-never-report"
    if mutation == "scalar":
        model["terms_evidence"] = secret
    elif mutation == "extra-field":
        reference["api_key"] = secret
    elif mutation == "array":
        path.write_text(json.dumps([secret]))
        reference.update(sha256=file_hash(path), bytes=path.stat().st_size)
    elif mutation == "backslash":
        reference["path"] = reference["path"].replace("/", "\\")
    else:
        external = tmp_path.parent / (tmp_path.name + "-external-terms.json")
        path.rename(external)
        path.symlink_to(external)
    report = _selected_report(project, config)
    assert report["ready"] is False
    assert "terms-evidence-invalid" in report["blockers"]
    assert report["evidence"]["terms"] is None
    assert secret not in json.dumps(report)


@pytest.mark.parametrize("mutation", ["missing", "invalid-json"])
def test_unreadable_runtime_profiles_block_handoff_without_substitution(
    project: Path, mutation: str
) -> None:
    config = _configuration(project)
    _authorize(project, config)
    profile = project / "hf/runtime-profiles.json"
    if mutation == "missing":
        profile.unlink()
    else:
        profile.write_text("not JSON")
    report = _selected_report(project, config)
    assert report["ready"] is False
    assert "runtime-profiles-invalid" in report["blockers"]
    assert report["profile"] is None
    assert report["maximum_generated_tokens"] is None


def test_missing_bound_protocol_input_is_retained_as_a_source_blocker(project: Path) -> None:
    config = _configuration(project)
    _authorize(project, config)
    (project / "benchmark/protocol/lock-spec.json").unlink()
    report = _selected_report(project, config)
    assert report["ready"] is False
    assert "source-input-unavailable:benchmark/protocol/lock-spec.json" in report["blockers"]
    assert "protocol-input-invalid" in report["blockers"]


def test_unknown_models_and_ambiguous_runtime_profiles_do_not_get_a_fallback(project: Path) -> None:
    with pytest.raises(ValueError, match="registered canary plan"):
        build_qualification_readiness(project, model_id="unknown/model", checked_on=DAY)
    path = project / "hf/runtime-profiles.json"
    profiles = json.loads(path.read_text())
    profiles["profiles"].append(profiles["profiles"][0] | {"profile_id": "ambiguous-profile"})
    write_json(path, profiles)
    report = build_qualification_readiness(project, model_id=MODEL, checked_on=DAY)["models"][0]
    assert "runtime-profile-ambiguous" in report["blockers"]
    assert report["profile"] is None


def test_local_zero_cost_attestation_cannot_override_nonzero_supplied_price(project: Path) -> None:
    config = _configuration(project)
    model = config["models"][MODEL]
    model["local_zero_cost"] = True
    model["base_url"] = "http://127.0.0.1:8080/v1"
    _replace_evidence(project, config, "price", base_url=model["base_url"])
    _replace_evidence(project, config, "terms", base_url=model["base_url"])
    _authorize(project, config)
    assert "local-zero-cost-conflicts-with-price" in _selected_report(project, config)["blockers"]


def test_readiness_does_not_construct_or_invoke_a_model_adapter(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def prohibited(*_args: Any, **_kwargs: Any) -> None:
        pytest.fail("offline readiness must not invoke an adapter or provider")

    monkeypatch.setattr("pelicanbench.adapters.OpenAICompatibleAdapter.__init__", prohibited)
    monkeypatch.setattr("urllib.request.urlopen", prohibited)
    config = _configuration(project)
    _authorize(project, config)
    assert _selected_report(project, config)["ready"] is True


@pytest.mark.parametrize(
    "changes", [{"status": "blocked"}, {"endpoint_kind": "command"}, {"max_tokens": 1_000_001}]
)
def test_registered_profile_must_be_executable_and_bounded(
    project: Path, changes: dict[str, Any]
) -> None:
    path = project / "hf/runtime-profiles.json"
    profiles = json.loads(path.read_text())
    profiles["profiles"][0].update(changes)
    write_json(path, profiles)
    report = build_qualification_readiness(project, model_id=MODEL, checked_on=DAY)["models"][0]
    assert "runtime-profile-not-executable-for-this-canary" in report["blockers"]


@pytest.mark.parametrize("day", ["2026-13-15", "15/12/2026"])
def test_checked_date_must_be_an_explicit_valid_iso_date(project: Path, day: str) -> None:
    with pytest.raises(ValueError, match="UTC date"):
        build_qualification_readiness(project, checked_on=day)


@pytest.mark.parametrize(
    ("changes", "blocker"),
    [
        ({"model_revision": "latest"}, "model-revision-not-pinned"),
        ({"api_key_environment": "INVALID KEY NAME"}, "credential-environment-name-invalid"),
        ({"local_zero_cost": "true"}, "local-zero-cost-flag-invalid"),
        ({"base_url": "https://provider.example:not-a-port/v1"}, "endpoint-invalid"),
    ],
)
def test_malformed_operational_inputs_fail_closed(
    project: Path, changes: dict[str, Any], blocker: str
) -> None:
    config = _configuration(project)
    _authorize(project, config)
    config["models"][MODEL].update(changes)
    assert blocker in _selected_report(project, config)["blockers"]


def test_unverifiable_git_or_protocol_is_a_blocker(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = _configuration(project)
    (project / "benchmark/protocol/v1-study-lock.json").write_text("not-json")
    original_run = subprocess.run

    def fail_git(arguments: list[str], **kwargs: Any) -> Any:
        if arguments[0] == "git":
            raise subprocess.TimeoutExpired(arguments, 15)
        return original_run(arguments, **kwargs)

    monkeypatch.setattr("pelicanbench.qualification_readiness.subprocess.run", fail_git)
    report = _selected_report(project, config)
    assert "checkout-unavailable" in report["blockers"]
    assert "checkout-content-unverified" in report["blockers"]
    assert "protocol-input-invalid" in report["blockers"]


def test_duplicate_canary_tasks_and_changed_candidate_commitment_are_detected(
    project: Path,
) -> None:
    path = project / "benchmark/tasks/v1-candidate-canary.jsonl"
    rows = path.read_text().splitlines()
    rows[-1] = rows[0]
    path.write_text("\n".join(rows) + "\n")
    commitment_path = project / "benchmark/tasks/v1-candidate-commitment.json"
    commitment = json.loads(commitment_path.read_text())
    commitment["commitment"] = "sha256:" + "0" * 64
    write_json(commitment_path, commitment)
    report = build_qualification_readiness(project, model_id=MODEL, checked_on=DAY)["models"][0]
    assert "candidate-commitment-mismatch" in report["blockers"]
    assert "canary-task-content-mismatch" in report["blockers"]


def test_local_zero_cost_authority_must_not_contain_a_positive_budget(project: Path) -> None:
    config = _configuration(project, local=True)
    _authorize(project, config, maximum_cost=1.0)
    assert (
        "local-zero-cost-authorization-must-be-zero"
        in _selected_report(project, config)["blockers"]
    )
