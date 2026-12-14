from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from pelicanbench.adapters import GenerationResult, OpenAICompatibleAdapter
from pelicanbench.cli import app

ROOT = Path(__file__).resolve().parents[2]
RUNNER = CliRunner()


def qualification_arguments(tmp_path: Path) -> list[str]:
    profiles = json.loads((ROOT / "hf/runtime-profiles.json").read_text())
    profiles["profiles"][0]["model_ids"] = ["openai/gpt-5.6-terra"]
    path = tmp_path / "profiles.json"
    path.write_text(json.dumps(profiles))
    return [
        "run-model-qualification",
        "--root",
        str(ROOT),
        "--base-url",
        "http://127.0.0.1:8000/v1",
        "--model-id",
        "openai/gpt-5.6-terra",
        "--model-revision",
        "revision-2026-12-14",
        "--benchmark-commit",
        "a" * 40,
        "--environment-digest",
        "sha256:" + "b" * 64,
        "--runtime-profiles",
        str(path),
        "--output",
        str(tmp_path / "runs"),
    ]


@pytest.mark.e2e
def test_canary_preview_executes_nothing_and_resume_retains_real_artifacts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []
    svg = (ROOT / "benchmark/fixtures/svg/pelican-bicycle-valid.svg").read_text()

    def generate(self, task, *, seed):
        calls.append((task.task_id, seed))
        return GenerationResult(task.task_id, svg, "image/svg+xml", svg, {"seed": seed})

    monkeypatch.setattr(OpenAICompatibleAdapter, "generate", generate)
    arguments = qualification_arguments(tmp_path)
    preview = RUNNER.invoke(app, arguments)
    assert preview.exit_code == 0, preview.output
    assert json.loads(preview.output)["status"] == "dry-run"
    assert not calls
    assert not (tmp_path / "runs").exists()
    monkeypatch.setenv("PELICAN_TEST_KEY", "example-secret-not-persisted")
    arguments += ["--api-key-environment", "PELICAN_TEST_KEY", "--execute"]
    first = RUNNER.invoke(app, arguments)
    assert first.exit_code == 0, first.output
    report = json.loads(first.output)
    assert report["executed_cells"] == 9
    assert report["evidence_level"] == "E2"
    assert not report["production_eligible"]
    assert not report["empirical_release_claim_permitted"]
    assert len(calls) == 9
    second = RUNNER.invoke(app, arguments)
    assert second.exit_code == 0, second.output
    assert json.loads(second.output)["resumed_cells"] == 9
    assert len(calls) == 9
    retained = list((tmp_path / "runs").rglob("*.json"))
    assert retained
    assert all("example-secret-not-persisted" not in path.read_text() for path in retained)


@pytest.mark.e2e
@pytest.mark.parametrize(
    ("option", "value"),
    [
        ("--base-url", "https://user:password@example.test/v1"),
        ("--base-url", "https://example.test/v1?api_key=secret"),
        ("--benchmark-commit", "main"),
        ("--environment-digest", "unknown"),
        ("--model-revision", "latest"),
        ("--model-id", "missing/model"),
    ],
)
def test_canary_rejects_unbound_or_secret_configuration(
    tmp_path: Path, option: str, value: str
) -> None:
    arguments = qualification_arguments(tmp_path)
    arguments[arguments.index(option) + 1] = value
    result = RUNNER.invoke(app, arguments)
    assert result.exit_code == 2
    assert not (tmp_path / "runs").exists()


@pytest.mark.e2e
def test_missing_runtime_profile_and_partial_execution_fail_closed(tmp_path: Path) -> None:
    arguments = qualification_arguments(tmp_path)
    arguments[arguments.index("--runtime-profiles") + 1] = str(ROOT / "hf/runtime-profiles.json")
    result = RUNNER.invoke(app, arguments)
    assert result.exit_code == 2
    assert "no runtime prompt profile" in result.output
    arguments = qualification_arguments(tmp_path)
    (tmp_path / "runs").mkdir()
    (tmp_path / "runs" / "unknown-receipt.json").write_text("{}")
    result = RUNNER.invoke(app, [*arguments, "--execute"])
    assert result.exit_code == 2
    assert (tmp_path / "runs" / "unknown-receipt.json").read_text() == "{}"


@pytest.mark.e2e
def test_stats_cli_validates_assumptions_and_refuses_legacy_reassessment(tmp_path: Path) -> None:
    spec = {
        "replicate_options": [3, 5, 7],
        "seed": 712,
        "target_power": 0.8,
        "tasks_per_model": 64,
        "baseline_probability": 0.5,
        "effect_size": 0.15,
        "intraclass_correlation": 0.1,
        "failure_probability": 0.0,
        "simulations": 1000,
    }
    source = tmp_path / "design.json"
    source.write_text(json.dumps(spec))
    output = tmp_path / "report.json"
    arguments = ["simulate-design-power", "--spec", str(source), "--output", str(output)]
    result = RUNNER.invoke(app, arguments)
    assert result.exit_code == 0, result.output
    report = json.loads(output.read_text())
    assert len(report["scenarios"]) == 3
    assert report["decision_eligible"]
    assert report["evidence_level"] == "E2"
    source.write_text(json.dumps({**spec, "failure_probability": "false"}))
    assert RUNNER.invoke(app, arguments).exit_code == 2
    legacy = RUNNER.invoke(
        app,
        [
            "blinded-replicate-reassessment",
            "--root",
            str(ROOT),
            "--source",
            "benchmark/fixtures/design/blinded-reassessment.jsonl",
            "--policy",
            "benchmark/design/replicate-reassessment.json",
            "--output",
            str(output),
        ],
    )
    assert legacy.exit_code == 2
    assert "fixed target" in legacy.output
    wave = RUNNER.invoke(
        app, ["plan-replicate-wave", "--root", str(ROOT), "--target-replicates", "4"]
    )
    assert wave.exit_code == 2


@pytest.mark.e2e
def test_judge_cli_requires_both_receipt_and_independent_digest(tmp_path: Path) -> None:
    base = ["evaluate-judge-panel", "--root", str(ROOT), "--output", str(tmp_path / "report.json")]
    assert RUNNER.invoke(app, [*base, "--calibration-receipt", "missing.json"]).exit_code == 2
    malformed = RUNNER.invoke(
        app,
        [
            *base,
            "--calibration-receipt",
            "missing.json",
            "--approved-receipt-hash",
            "sha256:" + "a" * 64,
        ],
    )
    assert malformed.exit_code == 2
    technical = RUNNER.invoke(app, base)
    assert technical.exit_code == 0, technical.output
    assert not json.loads(technical.output)["empirical_release_claim_permitted"]
