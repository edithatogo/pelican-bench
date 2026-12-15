#!/usr/bin/env python3
"""Run one pinned supplementary SVG canary on a public GitHub Actions CPU runner.

Downloads are immutable, checksum-verified, and require --execute in an approved
Actions context. The existing qualification executor retains all nine outcomes.
No provider account, key, paid hardware or model-eligibility promotion is used.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess  # nosec B404
import tarfile
import threading
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from pelicanbench.adapters import OpenAICompatibleAdapter
from pelicanbench.candidate import candidate_commitment_payload
from pelicanbench.io import content_hash, file_hash, read_json, write_json
from pelicanbench.pilot import load_tasks
from pelicanbench.protocol import verify_study_protocol
from pelicanbench.qualification import build_model_qualification_plan, execution_model_ids
from pelicanbench.qualification_readiness import observe_qualification_environment
from pelicanbench.qualification_runner import (
    run_model_qualification,
    verify_retained_model_qualification,
)
from pelicanbench.registry import (
    ModelRegistryEntry,
    load_runtime_profiles,
    runtime_profile_for_model,
)
from pelicanbench.response_retention import ResponseRetentionPolicy

REPOSITORY = "edithatogo/pelican-bench"
MODEL_ID = "Qwen/Qwen3-4B-GGUF:Q4_K_M"
CONFIG_PATH = "benchmark/models/local-cpu-canary.json"
PROFILES_PATH = "hf/local-cpu-runtime-profiles.json"
BASE_URL = "http://127.0.0.1:8080/v1"
MAX_SERVER_SECONDS = 75 * 60
LOCKED_FILES = {
    CONFIG_PATH,
    PROFILES_PATH,
    "scripts/run_local_cpu_canary.py",
    ".github/workflows/local-cpu-canary.yml",
    "docs/local-cpu-canary.md",
    "src/pelicanbench/response_retention.py",
}


def validate_actions_context(environment: dict[str, str], event: dict[str, Any]) -> None:
    """Refuse local, fork, private-repository and arbitrary-event execution."""
    if (
        environment.get("GITHUB_ACTIONS") != "true"
        or environment.get("GITHUB_REPOSITORY") != REPOSITORY
        or event.get("repository", {}).get("full_name") != REPOSITORY
        or event.get("repository", {}).get("private") is not False
    ):
        raise ValueError("execution requires this public repository's standard Actions runner")
    event_name = environment.get("GITHUB_EVENT_NAME")
    if event_name == "workflow_dispatch" and environment.get("GITHUB_REF") == "refs/heads/main":
        return
    pull = event.get("pull_request", {})
    if (
        event_name == "pull_request"
        and pull.get("head", {}).get("repo", {}).get("full_name") == REPOSITORY
        and pull.get("base", {}).get("repo", {}).get("full_name") == REPOSITORY
        and pull.get("base", {}).get("ref") == "main"
    ):
        return
    raise ValueError("execution requires a same-repository PR or a manual main-branch dispatch")


def build_definition(root: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Build the separate plan without changing the frozen prospective model panel."""
    config = read_json(root / CONFIG_PATH)
    model = ModelRegistryEntry.model_validate(config["model"])
    if (
        model.model_id != MODEL_ID
        or model.first_party
        or model.status != "candidate"
        or model.evaluation_role != "candidate"
        or model.license_status != "open"
        or model.eligible
        or model.remote_code_required
    ):
        raise ValueError("the local canary must remain the distinct unpromoted GGUF candidate")
    if model.model_id in execution_model_ids(
        read_json(root / "benchmark/models/prospective-panel.json")
    ):
        raise ValueError("the supplementary canary must not change the prospective panel")
    profile = runtime_profile_for_model(load_runtime_profiles(root / PROFILES_PATH), model.model_id)
    if (
        profile is None
        or profile.profile_id != model.runtime_profile
        or profile.endpoint_kind != "openai-compatible"
        or profile.status != "experimental"
        or profile.max_tokens != 2048
        or profile.temperature != 0
        or profile.timeout_seconds != 480
    ):
        raise ValueError("local runtime must retain the reviewed fixed output and timeout budgets")
    authorization = config["authorization"]
    if (
        type(authorization.get("maximum_requests")) is not int
        or authorization["maximum_requests"] != 9
        or type(authorization.get("maximum_generated_tokens")) is not int
        or authorization.get("maximum_generated_tokens") != 9 * profile.max_tokens
        or type(authorization.get("maximum_provider_cost_usd")) is not int
        or authorization.get("maximum_provider_cost_usd") != 0
        or any(
            authorization.get(field) is not False
            for field in (
                "provider_credentials_permitted",
                "paid_hardware_permitted",
                "production_eligibility_promotion_permitted",
                "prospective_panel_change_permitted",
            )
        )
    ):
        raise ValueError("local canary authorization does not match the fixed bounded scope")
    artifacts = config["artifacts"]
    if set(artifacts) != {"weights", "runtime", "model_license", "runtime_license"}:
        raise ValueError("the fixed model, runtime and both license artifacts are required")
    for record in artifacts.values():
        url = urlsplit(record["url"])
        if (
            url.scheme != "https"
            or url.hostname not in {"huggingface.co", "github.com", "raw.githubusercontent.com"}
            or any((url.username, url.password, url.query, url.fragment))
            or Path(record["filename"]).name != record["filename"]
            or record["filename"] in {"", ".", ".."}
            or re.fullmatch(r"[0-9a-f]{64}", record["sha256"]) is None
            or type(record["bytes"]) is not int
            or not 0 < record["bytes"] <= 3_000_000_000
        ):
            raise ValueError(
                "download artifacts must have safe immutable HTTPS identities and bounds"
            )
    weights = artifacts["weights"]
    revision_parts = weights["url"].split("/resolve/", 1)
    if len(revision_parts) != 2:
        raise ValueError("model weights require an immutable Hugging Face revision")
    model_revision = revision_parts[1].split("/", 1)[0]
    if (
        re.fullmatch(r"[0-9a-f]{40}", model_revision) is None
        or model.revision != f"{model_revision}:{weights['filename']}:{weights['sha256']}"
        or "/Qwen/Qwen3-4B-GGUF/resolve/" not in weights["url"]
    ):
        raise ValueError(
            "model revision must identify the exact official GGUF revision and weight bytes"
        )
    tasks = load_tasks(root / "benchmark/tasks/v1-candidate-canary.jsonl")
    candidates = {
        task.task_id: task for task in load_tasks(root / "benchmark/tasks/v1-candidate.jsonl")
    }
    if (
        len(tasks) != 9
        or len({task.task_id for task in tasks}) != 9
        or any(candidates.get(task.task_id) != task for task in tasks)
    ):
        raise ValueError("local qualification requires the unchanged nine canonical canary tasks")
    if candidate_commitment_payload(root) != read_json(
        root / "benchmark/tasks/v1-candidate-commitment.json"
    ):
        raise ValueError("candidate task commitment does not match the current task bytes")
    panel = {
        "cohorts": [{"cohort_id": "local-cpu-technical", "models": [model.model_id]}],
        "execution_stages": [{"cohort_id": "local-cpu-technical"}],
    }
    plan = build_model_qualification_plan(
        tasks, panel, benchmark_release=tasks[0].benchmark_release
    )
    settings = {
        "base_url": BASE_URL,
        "adapter_id": f"openai-compatible:{profile.profile_id}",
        "model_id": model.model_id,
        "model_revision": model.revision,
        "api_key_environment": None,
        "system_prompt": profile.system_prompt,
        "first_user_prefix": profile.first_user_prefix,
        "assistant_prefill": profile.assistant_prefill,
        "temperature": profile.temperature,
        "max_tokens": profile.max_tokens,
        "timeout_seconds": profile.timeout_seconds,
    }
    return config, plan, settings


class HTTPSOnlyRedirect(urllib.request.HTTPRedirectHandler):
    """Allow signed HTTPS delivery URLs without transport downgrade or credentials."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        parsed = urlsplit(newurl)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise urllib.error.URLError("artifact redirects require credential-free HTTPS")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download_verified(record: dict[str, Any], directory: Path) -> Path:
    """Stream a public immutable artifact and reject length or digest mismatches."""
    parsed = urlsplit(record["url"])
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ValueError("artifact downloads require credential-free HTTPS")
    target = directory / record["filename"]
    if target.exists():
        if (
            target.is_symlink()
            or target.stat().st_size != record["bytes"]
            or file_hash(target) != "sha256:" + record["sha256"]
        ):
            raise ValueError("existing download differs from its immutable identity")
        return target
    directory.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".partial")
    digest = hashlib.sha256()
    received = 0
    request = urllib.request.Request(
        record["url"], headers={"User-Agent": "pelicanbench-local-canary/1"}
    )
    try:
        # The committed definition admits only public HTTPS source hosts, with no credentials.
        opener = urllib.request.build_opener(HTTPSOnlyRedirect())
        with (
            opener.open(request, timeout=60) as response,
            temporary.open("xb") as handle,
        ):
            while chunk := response.read(1024 * 1024):
                received += len(chunk)
                if received > record["bytes"]:
                    raise ValueError("download exceeded its committed byte length")
                digest.update(chunk)
                handle.write(chunk)
        if received != record["bytes"] or digest.hexdigest() != record["sha256"]:
            raise ValueError("download differs from its immutable length or checksum")
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return target


def extract_runtime(archive_path: Path, directory: Path) -> Path:
    """Extract only a bounded, already checksum-verified runtime archive."""
    with tarfile.open(archive_path, "r:gz") as archive:
        members = archive.getmembers()
        if len(members) > 512 or sum(member.size for member in members) > 512 * 1024 * 1024:
            raise ValueError("runtime archive exceeds extraction limits")
        archive.extractall(directory, members=members, filter="data")
    binaries = [
        path for path in directory.rglob("llama-server") if path.is_file() and not path.is_symlink()
    ]
    if len(binaries) != 1:
        raise ValueError("pinned runtime must provide exactly one llama-server binary")
    return binaries[0]


def _local_json(path: str) -> dict[str, Any]:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(f"http://127.0.0.1:8080{path}", timeout=5) as response:
        payload = response.read(1024 * 1024 + 1)
    if len(payload) > 1024 * 1024:
        raise ValueError("local server observation exceeds its byte budget")
    result = json.loads(payload)
    if not isinstance(result, dict):
        raise ValueError("local server observation must be a JSON object")
    return result


def _source_identity(root: Path) -> dict[str, Any]:
    def git(*args: str) -> str:
        return subprocess.run(  # nosec B603, B607
            ["git", *args], cwd=root, check=True, capture_output=True, text=True, timeout=15
        ).stdout.strip()

    if git("status", "--porcelain=v1", "--untracked-files=all"):
        raise ValueError("local canary execution requires a clean committed checkout")
    lock = read_json(root / "benchmark/protocol/v1-study-lock.json")
    if not LOCKED_FILES.issubset({record["path"] for record in lock["files"]}):
        raise ValueError("local canary files require a recorded protocol amendment and lock")
    verification = verify_study_protocol(root, lock)
    if not verification.valid:
        raise ValueError("the current study protocol does not verify")
    return {
        "commit": git("rev-parse", "HEAD"),
        "tree": git("rev-parse", "HEAD^{tree}"),
        "protocol_sha256": file_hash(root / "benchmark/protocol/v1-study-lock.json"),
        "config_sha256": file_hash(root / CONFIG_PATH),
        "profiles_sha256": file_hash(root / PROFILES_PATH),
    }


def execute_canary(root: Path, output: Path, cache: Path) -> dict[str, Any]:
    event_path = Path(os.environ["GITHUB_EVENT_PATH"])
    with event_path.open("rb") as handle:
        event_payload = handle.read(2 * 1024 * 1024 + 1)
    if len(event_payload) > 2 * 1024 * 1024:
        raise ValueError("Actions event exceeds its byte budget")
    validate_actions_context(dict(os.environ), json.loads(event_payload))
    config, plan, settings = build_definition(root)
    source = _source_identity(root)
    write_json(output / "source.json", source)
    write_json(output / "plan.json", plan)
    write_json(output / "configuration.json", config)
    resources: dict[str, Path] = {}
    for name in ("model_license", "runtime_license", "runtime", "weights"):
        record = config["artifacts"][name]
        directory = output / "source-licenses" if name.endswith("license") else cache
        resources[name] = download_verified(record, directory)
    binary = extract_runtime(resources["runtime"], cache / "runtime")
    server_environment = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "LD_LIBRARY_PATH": str(binary.parent),
        "LANG": "C.UTF-8",
    }
    version = subprocess.run(  # nosec B603
        [str(binary), "--version"],
        env=server_environment,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    command = [
        str(binary),
        "--model",
        str(resources["weights"]),
        "--alias",
        MODEL_ID,
        "--host",
        "127.0.0.1",
        "--port",
        "8080",
        "--n-gpu-layers",
        "0",
        "--ctx-size",
        "4096",
        "--parallel",
        "1",
        "--threads",
        "4",
        "--threads-batch",
        "4",
        "--batch-size",
        "256",
        "--ubatch-size",
        "256",
        "--no-webui",
        "--no-context-shift",
        "--reasoning",
        "off",
        "--chat-template-kwargs",
        '{"enable_thinking":false}',
    ]
    write_json(
        output / "server-invocation.json",
        {
            "argv": command,
            "version": version.stdout + version.stderr,
            "binary_sha256": file_hash(binary),
        },
    )
    previous_no_proxy = os.environ.get("NO_PROXY")
    os.environ["NO_PROXY"] = "127.0.0.1,localhost,::1"
    with (output / "server.log").open("x", encoding="utf-8") as log:
        server = subprocess.Popen(
            command, env=server_environment, stdout=log, stderr=subprocess.STDOUT
        )  # nosec B603
        deadline = threading.Timer(MAX_SERVER_SECONDS, server.terminate)
        deadline.daemon = True
        deadline.start()
        try:
            end = time.monotonic() + 300
            while True:
                if server.poll() is not None:
                    raise RuntimeError("pinned local model server exited before readiness")
                try:
                    if _local_json("/health").get("status") == "ok":
                        break
                except (OSError, ValueError, urllib.error.URLError):
                    pass
                if time.monotonic() >= end:
                    raise TimeoutError(
                        "local model server did not become ready within five minutes"
                    )
                time.sleep(1)
            models = _local_json("/v1/models")
            if {row["id"] for row in models.get("data", [])} != {MODEL_ID}:
                raise ValueError("local endpoint does not identify the pinned candidate")
            write_json(output / "server-models.json", models)
            environment = observe_qualification_environment(root) | {
                "model_artifact": config["artifacts"]["weights"],
                "runtime_artifact": config["artifacts"]["runtime"],
                "server_binary_sha256": file_hash(binary),
                "server_version": version.stdout + version.stderr,
            }
            write_json(output / "environment.json", environment)
            digest = content_hash(environment)
            retention = ResponseRetentionPolicy(max_bytes=65536)
            scope = {
                "source": source,
                "plan_hash": content_hash(plan),
                "settings": settings,
                "environment_digest": digest,
                "response_retention": retention.as_dict(),
            }
            write_json(
                output / "authorization.json",
                config["authorization"]
                | {
                    "scope_hash": content_hash(scope),
                    "recorded_at": datetime.now(UTC).isoformat(),
                    "human_signature_claimed": False,
                    "response_retention": retention.as_dict(),
                },
            )
            adapter = OpenAICompatibleAdapter(**settings, response_retention=retention)
            run_model_qualification(
                plan,
                load_tasks(root / "benchmark/tasks/v1-candidate.jsonl"),
                adapter,
                output=output / "canary",
                benchmark_commit=source["commit"],
                environment_digest=digest,
                adapter_configuration_hash=content_hash(settings),
                response_retention=retention,
            )
            receipt = verify_retained_model_qualification(
                plan,
                load_tasks(root / "benchmark/tasks/v1-candidate.jsonl"),
                output=output / "canary",
                model_id=MODEL_ID,
                model_revision=settings["model_revision"],
                adapter_id=settings["adapter_id"],
                benchmark_commit=source["commit"],
                environment_digest=digest,
                adapter_configuration_hash=content_hash(settings),
                expected_executed_cells=9,
                expected_resumed_cells=0,
                response_retention=retention,
            )
            return {
                "schema_version": "local-cpu-canary-v1",
                "status": "canary-completed",
                "executed_cells": receipt["executed_cells"],
                "resumed_cells": receipt["resumed_cells"],
                "qualification_passed": all(row["qualified"] is True for row in receipt["results"]),
                "qualification_sha256": file_hash(output / "canary/qualification-report.json"),
                "results": receipt["results"],
                "source": source,
                "environment_digest": digest,
                "response_retention": retention.as_dict(),
                "maximum_generated_tokens": 18432,
                "provider_cost_usd": 0,
                "evidence_level": "E2",
                "production_eligible": False,
                "empirical_release_claim_permitted": False,
                "prospective_panel_changed": False,
            }
        finally:
            deadline.cancel()
            server.terminate()
            try:
                server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=15)
            if previous_no_proxy is None:
                os.environ.pop("NO_PROXY", None)
            else:
                os.environ["NO_PROXY"] = previous_no_proxy


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, default=Path("artifacts/local-cpu-canary"))
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output.resolve()
    if not output.is_relative_to(root / "artifacts") or output == root / "artifacts":
        parser.error("evidence must use a new directory inside artifacts")
    output.mkdir(parents=True, exist_ok=False)
    try:
        if args.execute:
            cache = Path(os.environ["RUNNER_TEMP"]).resolve() / "pelicanbench-local-cpu-canary"
            result = execute_canary(root, output, cache)
        else:
            config, plan, settings = build_definition(root)
            result = {
                "status": "dry-run",
                "model_id": MODEL_ID,
                "requests": len(plan["cells"]),
                "maximum_generated_tokens": config["authorization"]["maximum_generated_tokens"],
                "provider_cost_usd": 0,
                "plan_hash": content_hash(plan),
                "settings": settings,
                "executed_cells": 0,
                "production_eligible": False,
            }
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        RuntimeError,
        subprocess.SubprocessError,
    ) as exc:
        result = {
            "status": "execution-failed",
            "error_type": type(exc).__name__,
            "error": str(exc)[-2000:],
            "executed_cells": None,
            "production_eligible": False,
            "empirical_release_claim_permitted": False,
        }
    write_json(output / "actions-summary.json", result)
    (output / "summary.md").write_text(
        "# Local CPU SVG canary\n\n"
        f"Status: **{result['status']}**. Executed cells: **{result.get('executed_cells')}**. "
        f"Technical qualification passed: **{result.get('qualification_passed', False)}**.\n\n"
        "Official pinned Qwen3-4B GGUF Q4_K_M; local CPU inference with no provider key or charge. "
        "The artifact retains all completed cell success/failure records and verified outputs. "
        "Job success means the nine-cell execution evidence verified; inspect the qualification result separately. "
        "This candidate is not promoted to the prospective panel, empirical validity or production eligibility.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, sort_keys=True))
    return int(result["status"] == "execution-failed")


if __name__ == "__main__":
    raise SystemExit(main())
