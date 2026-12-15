#!/usr/bin/env python3
"""Retain an Actions readiness report and optionally run one approved SVG canary."""

from __future__ import annotations

import argparse
import json
import os

# Subprocess entry points are fixed and never invoke a shell; see each call below.
import subprocess  # nosec B404
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pelicanbench.io import content_hash, file_hash, write_json
from pelicanbench.pilot import load_tasks
from pelicanbench.qualification import load_default_model_qualification_plan
from pelicanbench.qualification_readiness import (
    build_qualification_readiness,
    observe_qualification_environment,
)


def run_actions_qualification(
    root: Path,
    output: Path,
    *,
    configuration_text: str = "",
    authorizations_text: str = "",
    model_id: str | None = None,
    runtime_profiles: str = "hf/runtime-profiles.json",
    execute: bool = False,
    event_name: str = "",
    ref: str = "",
    checked_on: str,
) -> dict[str, Any]:
    """Keep preparation independent of network execution and retain failed attempts."""
    if execute and (event_name != "workflow_dispatch" or ref != "refs/heads/main"):
        raise ValueError("live qualification requires a manual workflow dispatch on main")
    if execute and not model_id:
        raise ValueError("select exactly one registered model for live qualification")
    configuration = json.loads(configuration_text or "{}")
    if not isinstance(configuration, dict):
        raise ValueError("PB_CANARY_CONFIG must be a JSON object without credential values")
    authorizations = json.loads(authorizations_text or "{}")
    models = configuration.get("models", {})
    if (
        not isinstance(authorizations, dict)
        or not isinstance(models, dict)
        or set(authorizations) - set(models)
        or any(not isinstance(value, dict) for value in authorizations.values())
    ):
        raise ValueError("PB_CANARY_AUTHORIZATIONS must map configured model IDs to review records")
    if any(
        not isinstance(value, dict)
        or value.get("api_key_environment") not in (None, "PB_PROVIDER_KEY")
        for value in models.values()
    ):
        raise ValueError("Actions may use only the dedicated PB_PROVIDER_KEY credential")
    root = root.resolve()
    output = output.resolve()
    if not output.is_relative_to(root / "artifacts") or output == root / "artifacts":
        raise ValueError("Actions evidence must use a new directory inside artifacts")
    output.mkdir(parents=True, exist_ok=False)
    for identifier, authorization in sorted(authorizations.items()):
        selected = models[identifier]
        if not isinstance(selected, dict) or "authorization_evidence" in selected:
            raise ValueError("supply exactly one authorization evidence source per model")
        digest = content_hash(authorization).split(":", 1)[1]
        path = write_json(output / "authorizations" / f"{digest}.json", authorization)
        selected["authorization_evidence"] = {
            "path": path.relative_to(root).as_posix(),
            "sha256": file_hash(path),
            "bytes": path.stat().st_size,
        }
    environment = observe_qualification_environment(root)
    environment_path = write_json(output / "runtime-environment.json", environment)
    # Literal, read-only Git arguments use the controlled Actions runner PATH.
    actual_commit = subprocess.run(  # nosec B603 B607
        ["git", "rev-parse", "HEAD"], cwd=root, text=True, capture_output=True, check=True
    ).stdout.strip()
    configuration.setdefault("benchmark_commit", actual_commit)
    configuration.setdefault("environment_digest", content_hash(environment))
    configuration.setdefault(
        "environment_evidence",
        {
            "path": environment_path.relative_to(root).as_posix(),
            "sha256": file_hash(environment_path),
            "bytes": environment_path.stat().st_size,
        },
    )
    report = build_qualification_readiness(
        root,
        configuration=configuration,
        runtime_profiles=runtime_profiles,
        model_id=model_id,
        checked_on=checked_on,
    )
    write_json(output / "readiness.json", report)
    result: dict[str, Any] = {
        "schema_version": "1.0.0",
        "status": "ready-for-reviewed-execution" if report["ready"] else "blocked",
        "execution_requested": execute,
        "execution_started": False,
        "executed_cells": 0,
        "resumed_cells": 0,
        "readiness_sha256": file_hash(output / "readiness.json"),
        "environment_digest": content_hash(environment),
        "evidence_level": "E2",
        "production_eligible": False,
        "empirical_release_claim_permitted": False,
    }
    if execute and report["ready"]:
        selected = configuration["models"][model_id]
        command = [
            sys.executable,
            "-m",
            "pelicanbench.cli",
            "run-model-qualification",
            "--root",
            str(root),
            "--base-url",
            selected["base_url"],
            "--model-id",
            str(model_id),
            "--model-revision",
            selected["model_revision"],
            "--benchmark-commit",
            actual_commit,
            "--environment-digest",
            content_hash(environment),
            "--runtime-profiles",
            runtime_profiles,
            "--output",
            str(output / "canary"),
            "--execute",
        ]
        if selected.get("api_key_environment") is not None:
            command.extend(["--api-key-environment", selected["api_key_environment"]])
        result["execution_started"] = True
        with (output / "execution.log").open("x", encoding="utf-8") as log:
            try:
                # Only a ready canary dispatched on main reaches this fixed module.
                # This interpreter receives separate argv values without a shell.
                completed = subprocess.run(  # nosec B603
                    command,
                    cwd=root,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=False,
                    timeout=1800,
                )
            except subprocess.TimeoutExpired:
                result["status"] = "execution-timeout"
                result["executed_cells"] = None
            else:
                result["exit_code"] = completed.returncode
                from pelicanbench.qualification_runner import verify_retained_model_qualification

                expected = report["models"][0]
                try:
                    qualification = verify_retained_model_qualification(
                        load_default_model_qualification_plan(root),
                        load_tasks(root / "benchmark/tasks/v1-candidate.jsonl"),
                        output=output / "canary",
                        model_id=str(model_id),
                        model_revision=selected["model_revision"],
                        adapter_id=f"openai-compatible:{expected['profile']['profile_id']}",
                        benchmark_commit=actual_commit,
                        environment_digest=content_hash(environment),
                        adapter_configuration_hash=expected["adapter_configuration_hash"],
                        expected_executed_cells=expected["maximum_requests"],
                        expected_resumed_cells=0,
                    )
                except (OSError, ValueError, KeyError, TypeError):
                    result["status"] = "invalid-execution-evidence"
                    result["executed_cells"] = None
                else:
                    result["status"] = (
                        "qualification-completed"
                        if completed.returncode == 0
                        and all(item["qualified"] is True for item in qualification["results"])
                        else "qualification-failed"
                    )
                    result["executed_cells"] = qualification["executed_cells"]
                    result["resumed_cells"] = qualification["resumed_cells"]
                    result["qualification_sha256"] = file_hash(
                        output / "canary/qualification-report.json"
                    )
    write_json(output / "actions-summary.json", result)
    lines = [
        "# SVG model qualification",
        "",
        f"Status: **{result['status']}**. Provider execution requested: **{execute}**.",
        "",
        "| Registered model | Ready | Requests | Maximum generated tokens | Missing controls |",
        "|---|---|---:|---:|---|",
    ]
    for model in report["models"]:
        blockers = ", ".join(str(item).replace("|", "/") for item in model["blockers"])
        lines.append(
            f"| {model['model_id']} | {model['ready']} | {model['maximum_requests']} | "
            f"{model['maximum_generated_tokens']} | {blockers or 'None'} |"
        )
    lines.extend(
        [
            "",
            "The artifact retains the measured runtime and full readiness report. "
            "A successful report job does not mean that a model ran or became eligible.",
            "",
        ]
    )
    (output / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path())
    parser.add_argument(
        "--output", type=Path, default=Path("artifacts/model-qualification-actions")
    )
    args = parser.parse_args()
    execute_value = os.environ.get("PB_CANARY_EXECUTE", "false")
    if execute_value not in {"true", "false"}:
        parser.error("PB_CANARY_EXECUTE must be true or false")
    execute = execute_value == "true"
    try:
        result = run_actions_qualification(
            args.root,
            args.output,
            configuration_text=os.environ.get("PB_CANARY_CONFIG", ""),
            authorizations_text=os.environ.get("PB_CANARY_AUTHORIZATIONS", ""),
            model_id=os.environ.get("PB_CANARY_MODEL", "") or None,
            runtime_profiles=os.environ.get("PB_CANARY_RUNTIME_PROFILES", "")
            or "hf/runtime-profiles.json",
            execute=execute,
            event_name=os.environ.get("GITHUB_EVENT_NAME", ""),
            ref=os.environ.get("GITHUB_REF", ""),
            checked_on=datetime.now(UTC).date().isoformat(),
        )
    except (OSError, ValueError, subprocess.CalledProcessError):
        # Configuration may be operator-supplied; never echo malformed raw JSON.
        print("Qualification configuration or evidence is invalid; no successful run is claimed.")
        return 2
    print(json.dumps(result, sort_keys=True))
    return int(execute and result["status"] != "qualification-completed")


if __name__ == "__main__":
    raise SystemExit(main())
