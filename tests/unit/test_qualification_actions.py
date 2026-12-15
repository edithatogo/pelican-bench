from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from pelicanbench import qualification_runner
from pelicanbench.io import file_hash, read_json, write_json

pytestmark = pytest.mark.unit
MODEL = "openai/gpt-5.6-terra"


@pytest.fixture
def driver(root: Path):
    spec = importlib.util.spec_from_file_location(
        "qualification_actions_test", root / "scripts/run_model_qualification_actions.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def setup(driver, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    commands = []
    readiness_calls = []
    state = SimpleNamespace(ready=False, timeout=False, evidence="valid")
    output = tmp_path / "artifacts/qualification"

    def readiness(root, **kwargs):
        readiness_calls.append(kwargs)
        environment = kwargs["configuration"]["environment_evidence"]
        path = root / environment["path"]
        assert file_hash(path) == environment["sha256"]
        return {
            "ready": state.ready,
            "models": [
                {
                    "model_id": MODEL,
                    "ready": state.ready,
                    "maximum_requests": 9,
                    "maximum_generated_tokens": 108_000,
                    "profile": {"profile_id": "test-explicit-profile"},
                    "adapter_configuration_hash": "sha256:" + "b" * 64,
                    "blockers": [] if state.ready else ["runtime-profile-missing"],
                }
            ],
        }

    def run(command, **kwargs):
        commands.append(command)
        if command[:2] == ["git", "rev-parse"]:
            return subprocess.CompletedProcess(command, 0, "a" * 40 + "\n", "")
        assert command[:3] == [driver.sys.executable, "-m", "pelicanbench.cli"]
        assert command[3] == "run-model-qualification"
        assert kwargs["timeout"] == 1800
        if state.timeout:
            (output / "canary").mkdir()
            (output / "canary/partial.txt").write_text("retained attempted work")
            raise subprocess.TimeoutExpired(command, 1800)
        if state.evidence != "missing":
            write_json(
                output / "canary/qualification-report.json",
                {
                    "executed_cells": 9,
                    "resumed_cells": 0,
                    "results": [{"qualified": state.evidence != "unqualified"}],
                },
            )
        return subprocess.CompletedProcess(command, 0)

    def verify(plan, tasks, **kwargs):
        assert kwargs["model_id"] == MODEL
        assert kwargs["benchmark_commit"] == "a" * 40
        assert kwargs["adapter_id"] == "openai-compatible:test-explicit-profile"
        assert kwargs["adapter_configuration_hash"] == "sha256:" + "b" * 64
        assert kwargs["expected_executed_cells"] == 9
        assert kwargs["expected_resumed_cells"] == 0
        if state.evidence == "tampered":
            raise ValueError("retained evidence does not verify")
        return read_json(kwargs["output"] / "qualification-report.json")

    monkeypatch.setattr(driver, "build_qualification_readiness", readiness)
    monkeypatch.setattr(
        driver, "observe_qualification_environment", lambda _root: {"fixture": "runtime"}
    )
    monkeypatch.setattr(driver.subprocess, "run", run)
    monkeypatch.setattr(driver, "load_default_model_qualification_plan", lambda _root: {})
    monkeypatch.setattr(driver, "load_tasks", lambda _path: [])
    monkeypatch.setattr(qualification_runner, "verify_retained_model_qualification", verify)
    return SimpleNamespace(
        driver=driver,
        root=tmp_path,
        output=output,
        commands=commands,
        readiness_calls=readiness_calls,
        state=state,
    )


def _config() -> str:
    return json.dumps(
        {
            "models": {
                MODEL: {
                    "base_url": "https://provider.example/v1",
                    "model_revision": "fixed-test-revision",
                    "api_key_environment": "PB_PROVIDER_KEY",
                }
            }
        }
    )


@pytest.mark.parametrize(
    "event,ref", [("pull_request", "refs/pull/207/merge"), ("push", "refs/heads/main")]
)
def test_automatic_report_never_executes_even_when_ready(setup, event, ref) -> None:
    setup.state.ready = True
    result = setup.driver.run_actions_qualification(
        setup.root,
        setup.output,
        configuration_text=_config(),
        event_name=event,
        ref=ref,
        checked_on="2026-12-15",
    )
    assert result["executed_cells"] == 0
    assert not result["execution_started"]
    assert setup.commands == [["git", "rev-parse", "HEAD"]]
    assert (setup.output / "summary.md").exists()
    with pytest.raises(FileExistsError):
        setup.driver.run_actions_qualification(setup.root, setup.output, checked_on="2026-12-15")


@pytest.mark.parametrize(
    "event,ref", [("push", "refs/heads/main"), ("workflow_dispatch", "refs/heads/branch")]
)
def test_live_execution_rejects_automatic_or_nonmain_context(setup, event, ref) -> None:
    with pytest.raises(ValueError, match="manual workflow dispatch on main"):
        setup.driver.run_actions_qualification(
            setup.root,
            setup.output,
            execute=True,
            model_id=MODEL,
            event_name=event,
            ref=ref,
            checked_on="2026-12-15",
        )
    assert not setup.commands
    assert not setup.output.exists()


def test_requested_execution_with_missing_controls_only_retains_blocked_report(setup) -> None:
    result = setup.driver.run_actions_qualification(
        setup.root,
        setup.output,
        execute=True,
        model_id=MODEL,
        event_name="workflow_dispatch",
        ref="refs/heads/main",
        checked_on="2026-12-15",
    )
    assert result["status"] == "blocked"
    assert result["execution_requested"]
    assert not result["execution_started"]
    assert setup.commands == [["git", "rev-parse", "HEAD"]]


@pytest.mark.parametrize("timeout", [False, True])
def test_manual_ready_execution_reuses_cli_and_retains_failures(
    setup, monkeypatch, timeout
) -> None:
    setup.state.ready = True
    setup.state.timeout = timeout
    monkeypatch.setenv("PB_PROVIDER_KEY", "fixture-value-never-in-evidence")
    result = setup.driver.run_actions_qualification(
        setup.root,
        setup.output,
        configuration_text=_config(),
        model_id=MODEL,
        execute=True,
        event_name="workflow_dispatch",
        ref="refs/heads/main",
        checked_on="2026-12-15",
    )
    assert len(setup.commands) == 2
    command = setup.commands[1]
    assert command[command.index("--model-id") + 1] == MODEL
    assert command[command.index("--api-key-environment") + 1] == "PB_PROVIDER_KEY"
    assert not any("fixture-value-never-in-evidence" in item for item in command)
    assert not any(
        "fixture-value-never-in-evidence" in path.read_text()
        for path in setup.output.rglob("*")
        if path.is_file()
    )
    assert result["execution_started"]
    if timeout:
        assert result["status"] == "execution-timeout"
        assert result["executed_cells"] is None
        assert (setup.output / "canary/partial.txt").read_text() == "retained attempted work"
    else:
        assert result["status"] == "qualification-completed"
        assert result["executed_cells"] == 9
    assert not result["empirical_release_claim_permitted"]


def test_external_authorization_is_hashed_outside_tracked_source(setup) -> None:
    approval = {"purpose": "synthetic-only", "scope_hash": "sha256:" + "1" * 64}
    setup.driver.run_actions_qualification(
        setup.root,
        setup.output,
        configuration_text=_config(),
        authorizations_text=json.dumps({MODEL: approval}),
        checked_on="2026-12-15",
    )
    configuration = setup.readiness_calls[0]["configuration"]
    binding = configuration["models"][MODEL]["authorization_evidence"]
    path = setup.root / binding["path"]
    assert path.is_relative_to(setup.output / "authorizations")
    assert read_json(path) == approval
    assert file_hash(path) == binding["sha256"]
    assert configuration["benchmark_commit"] == "a" * 40


@pytest.mark.parametrize("evidence", ["missing", "tampered", "unqualified"])
def test_exit_zero_without_verified_qualified_evidence_never_completes(setup, evidence) -> None:
    setup.state.ready = True
    setup.state.evidence = evidence
    result = setup.driver.run_actions_qualification(
        setup.root,
        setup.output,
        configuration_text=_config(),
        model_id=MODEL,
        execute=True,
        event_name="workflow_dispatch",
        ref="refs/heads/main",
        checked_on="2026-12-15",
    )
    assert result["exit_code"] == 0
    assert result["status"] != "qualification-completed"
    assert not result["production_eligible"]


def test_actions_refuses_using_other_runtime_credentials(setup) -> None:
    config = json.loads(_config())
    config["models"][MODEL]["api_key_environment"] = "ACTIONS_RUNTIME_TOKEN"
    with pytest.raises(ValueError, match="dedicated PB_PROVIDER_KEY"):
        setup.driver.run_actions_qualification(
            setup.root,
            setup.output,
            configuration_text=json.dumps(config),
            checked_on="2026-12-15",
        )
    assert not setup.output.exists()
    assert not setup.commands
