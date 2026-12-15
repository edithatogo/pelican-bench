#!/usr/bin/env python3
"""Observe repository maintenance and prepare bounded, unexecuted agent handoffs."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import re
import selectors
import signal

# Fixed, read-only Git/GitHub commands; no shell or PR code.
import subprocess  # nosec B404
import sys
import tempfile
import time
from collections.abc import Callable
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any

REPOSITORY = "edithatogo/pelican-bench"
REPOSITORY_ID = 1318907000
STANDARDS_REPOSITORY = "edithatogo/repository-standards"
TRACK = "t20-maturity-drift-releases-and-maintenance"
MAX_INPUT_BYTES = 4 * 1024 * 1024
MAX_ARTIFACT_BYTES = 512 * 1024
MAX_PRS = 100
MAX_RUNS_PER_SUBJECT = 8
SHA = re.compile(r"[0-9a-f]{40}")
PR_FIELDS = (
    "number,isDraft,isCrossRepository,baseRefName,baseRefOid,headRefName,headRefOid,"
    "labels,reviewDecision,mergeable,mergeStateStatus,statusCheckRollup"
)
TASK_CLASSES = {
    "inspect_checks": "ci_failure_inspection",
    "inspect_conflict": "merge_conflict_inspection",
    "inspect_base_update": "base_update_inspection",
    "inspect_merge_candidate": "merge_candidate_inspection",
}
PRESERVATION_DIRECTIVES = [
    "Read AGENTS.md, conductor/index.md and the T20 plan before proposing changes.",
    "Use one integrator and one writer for each overlapping path; reconcile current ownership.",
    "Reobserve the exact repository, PR head and current base before any subsequent action.",
    "Preserve required checks, existing holds, Renovate authority and all benchmark contracts.",
    "Do not promote normative tasks, ontologies, rubrics, scorers or frozen study evidence.",
    "Keep sealed content, credentials and rights-restricted material out of public artifacts.",
    "Run the relevant tests and scripts/harness.sh before reporting implementation completion.",
    "This handoff grants no inference, write, rerun, merge, publication or release authority.",
]


class ObservationError(ValueError):
    """A fixed diagnostic code, never provider text or subprocess output."""


def decode_json(raw: bytes, maximum: int = MAX_INPUT_BYTES) -> Any:
    if not isinstance(raw, bytes) or not 0 < len(raw) <= maximum:
        raise ObservationError("input_size")

    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ObservationError("duplicate_json_key")
            result[key] = value
        return result

    def constant(_: str) -> None:
        raise ObservationError("nonfinite_json")

    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=constant)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ObservationError("invalid_json") from None


def validate_config(config: Any) -> dict[str, Any]:
    if not isinstance(config, dict):
        raise ObservationError("configuration_shape")
    standards, agent = config.get("standards"), config.get("agent")
    if (
        type(config.get("schema_version")) is not int
        or config["schema_version"] != 1
        or config.get("repository") != REPOSITORY
        or type(config.get("repository_id")) is not int
        or config["repository_id"] != REPOSITORY_ID
        or config.get("default_branch", "main") != "main"
        or not isinstance(standards, dict)
        or standards.get("repository") != STANDARDS_REPOSITORY
        or not isinstance(standards.get("revision"), str)
        or SHA.fullmatch(standards["revision"]) is None
        or not isinstance(agent, dict)
        or agent.get("mode") != "handoff_only"
        or agent.get("track") != TRACK
        or any(
            type(agent.get(field)) is not int or not 1 <= agent[field] <= 2
            for field in ("max_prs_per_run", "max_repair_iterations")
        )
    ):
        raise ObservationError("configuration_identity_or_authority")
    return config


def run_bounded(
    command: list[str],
    *,
    cwd: Path | None = None,
    maximum: int = MAX_INPUT_BYTES,
    timeout: float = 30,
) -> bytes:
    """Run fixed read commands without a shell, bounding time and captured stdout."""
    environment = {
        key: os.environ[key]
        for key in ("PATH", "SYSTEMROOT", "WINDIR", "SSL_CERT_FILE", "GH_TOKEN")
        if key in os.environ
    }
    environment.update(
        GH_HOST="github.com",
        GH_PROMPT_DISABLED="1",
        GH_NO_UPDATE_NOTIFIER="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_TERMINAL_PROMPT="0",
        GIT_NO_REPLACE_OBJECTS="1",
        LC_ALL="C",
    )
    process = None
    output = bytearray()
    deadline = time.monotonic() + timeout
    try:
        # Callers supply fixed read-only argv; captured output and time are bounded.
        process = subprocess.Popen(  # nosec B603
            command,
            cwd=cwd,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        if process.stdout is None:
            raise ObservationError("command_unavailable")
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while selector.get_map():
                if time.monotonic() >= deadline:
                    raise ObservationError("command_timeout")
                for key, _ in selector.select(min(0.1, max(0, deadline - time.monotonic()))):
                    chunk = os.read(key.fileobj.fileno(), min(8192, maximum + 1 - len(output)))
                    if not chunk:
                        selector.unregister(key.fileobj)
                    output.extend(chunk)
                    if len(output) > maximum:
                        raise ObservationError("command_output_budget")
        if process.wait(timeout=max(0.001, deadline - time.monotonic())):
            raise ObservationError("command_unavailable")
    except subprocess.TimeoutExpired:
        raise ObservationError("command_timeout") from None
    except (OSError, subprocess.SubprocessError):
        raise ObservationError("command_unavailable") from None
    finally:
        if process is not None:
            if process.poll() is None:
                # The process may exit between poll and group termination.
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            if process.stdout is not None:
                process.stdout.close()
    return bytes(output)


def local_revision(root: Path) -> str:
    raw = run_bounded(["git", "rev-parse", "--verify", "HEAD"], cwd=root, maximum=128)
    revision = raw.decode("ascii", errors="replace").strip()
    if SHA.fullmatch(revision) is None:
        raise ObservationError("checkout_revision")
    return revision


def load_standards(root: Path, expected_revision: str) -> tuple[ModuleType, ModuleType]:
    root = root.resolve()
    if local_revision(root) != expected_revision:
        raise ObservationError("standards_revision_changed")
    dirty = run_bounded(["git", "status", "--porcelain", "--untracked-files=normal"], cwd=root)
    if dirty:
        raise ObservationError("standards_checkout_changed")
    scripts = root / "scripts"
    sys.path.insert(0, str(scripts))
    try:
        names = (
            "pr_integration_plan",
            "public_ci_failure_intake",
            "maintenance_ci_recovery",
            "merge_conflict_controller",
            "merge_conflict_github",
        )
        modules = [importlib.import_module(name) for name in names]
        if any(
            Path(module.__file__ or "").resolve() != scripts / (name + ".py")
            for name, module in zip(names, modules, strict=True)
        ):
            raise ObservationError("standards_import_origin")
    except ImportError:
        raise ObservationError("standards_import_unavailable") from None
    finally:
        sys.path.remove(str(scripts))
    return modules[0], modules[1]


def read_inventory() -> bytes:
    return run_bounded(
        [
            "gh",
            "pr",
            "list",
            "--repo",
            REPOSITORY,
            "--state",
            "open",
            "--limit",
            "101",
            "--json",
            PR_FIELDS,
        ]
    )


def authority() -> dict[str, Any]:
    return {
        "write_authorized": False,
        "rerun_authorized": False,
        "merge_authorized": False,
        "inference_authorized": False,
        "agent_execution_status": "not_executed",
        "repair_verified": False,
        "all_checks_green_verified": False,
    }


def base_receipt(config: dict[str, Any] | None, source_revision: str | None) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "mode": "observe_only",
        "repository": REPOSITORY,
        "repository_id": REPOSITORY_ID,
        "source_revision": source_revision,
        "standards_revision": config["standards"]["revision"] if config else None,
        "observed_at": datetime.now(UTC).isoformat(),
        **authority(),
        "state": "held",
        "holds": [],
        "snapshot_complete": False,
        "applicable_checks_complete": False,
        "pr_inventory": {
            "state": "unobservable",
            "complete": False,
            "count": None,
            "maximum": MAX_PRS,
        },
        "ci_inventory_complete": False,
        "pull_requests": [],
        "default_branch_diagnostics": [],
    }


def queue_document(
    config: dict[str, Any] | None, receipt: dict[str, Any], tasks: list[dict[str, Any]]
) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "mode": "handoff_only",
        "repository": REPOSITORY,
        "repository_id": REPOSITORY_ID,
        "source_revision": receipt["source_revision"],
        "standards_revision": config["standards"]["revision"] if config else None,
        "receipt_sha256": hashlib.sha256(encode(receipt)).hexdigest(),
        **authority(),
        "track": TRACK,
        "maximum_tasks": config["agent"]["max_prs_per_run"] if config else 0,
        "max_repair_iterations": config["agent"]["max_repair_iterations"] if config else 0,
        "preservation_directives": PRESERVATION_DIRECTIVES,
        "tasks": tasks,
    }


def live_identity(get: Callable[..., Any], source_revision: str) -> None:
    metadata = get("/repos/" + REPOSITORY)
    if (
        not isinstance(metadata, dict)
        or type(metadata.get("id")) is not int
        or metadata["id"] != REPOSITORY_ID
        or metadata.get("full_name") != REPOSITORY
        or metadata.get("default_branch") != "main"
        or metadata.get("private") is not False
        or metadata.get("visibility") != "public"
        or any(metadata.get(key) is not False for key in ("archived", "disabled", "fork"))
    ):
        raise ObservationError("repository_identity_changed")
    branch = get("/repos/" + REPOSITORY + "/git/ref/heads/main")
    if (
        not isinstance(branch, dict)
        or branch.get("ref") != "refs/heads/main"
        or not isinstance(branch.get("object"), dict)
        or branch["object"].get("type") != "commit"
        or branch["object"].get("sha") != source_revision
    ):
        raise ObservationError("default_branch_revision_changed")


def run_diagnostics(subject: dict[str, Any], intake: ModuleType) -> list[dict[str, Any]]:
    diagnostics = []
    for run in subject.get("runs", [])[:MAX_RUNS_PER_SUBJECT]:
        if not isinstance(run, dict) or any(
            type(run.get(key)) is not int or not 0 < run[key] < 2**63
            for key in ("workflow_id", "run_id", "attempt")
        ):
            continue
        diagnostics.append(
            {
                "workflow_id": run["workflow_id"],
                "run_id": run["run_id"],
                "attempt": run["attempt"],
                "conclusion": run.get("conclusion")
                if run.get("conclusion") in intake.CONCLUSIONS
                else "unknown",
                "status": run.get("status") if run.get("status") in intake.STATUSES else "unknown",
                "diagnosis": run.get("diagnosis")
                if run.get("diagnosis")
                in {
                    "job_identity_mismatch",
                    "no_job_detail",
                    "test_step_failed",
                    "other_step_failed",
                    "startup_or_provider_hold",
                    "job_detail_incomplete",
                    "job_detail_budget",
                    "run_state_unobservable",
                }
                else "unclassified",
            }
        )
    return diagnostics


def ci_binding(row: dict[str, Any], subjects: list[Any]) -> tuple[str, dict[str, Any] | None]:
    matches = [
        item
        for item in subjects
        if isinstance(item, dict)
        and item.get("kind") == "pr"
        and item.get("number") == row["number"]
    ]
    if len(matches) != 1:
        return "unobserved", None
    subject = matches[0]
    if subject.get("head_sha") != row["head_sha"] or subject.get("base_sha") != row["base_sha"]:
        return "revision_changed", None
    if subject.get("refs_stable") is not True or subject.get("historical_only") is not False:
        return "refs_unverified", None
    if (
        not isinstance(subject.get("run_coverage"), dict)
        or subject["run_coverage"].get("complete") is not True
    ):
        return "run_coverage_incomplete", None
    if subject.get("state") == "no_exact_run_seen" or not subject.get("runs"):
        return "no_exact_run_seen", subject
    if subject.get("state") != "exact_runs_observed":
        return "unobserved", None
    return "exact_runs_observed", subject


def collect(
    config: dict[str, Any],
    source_revision: str,
    planner: ModuleType,
    intake: ModuleType,
    get: Callable[..., Any],
    inventory_reader: Callable[[], bytes] = read_inventory,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Use central policies; this adapter only binds and sanitizes their observations."""
    validate_config(config)
    if SHA.fullmatch(source_revision) is None:
        raise ObservationError("checkout_revision")
    receipt = base_receipt(config, source_revision)
    live_identity(get, source_revision)
    raw = inventory_reader()
    inventory = decode_json(raw)
    if not isinstance(inventory, list) or len(inventory) > MAX_PRS + 1:
        raise ObservationError("pr_inventory_shape")
    if len(inventory) == MAX_PRS + 1:
        receipt["pr_inventory"].update(state="capped", count=MAX_PRS + 1)
        receipt["holds"].append("pr_inventory_overflow")
        return receipt, queue_document(config, receipt, [])
    # The source parser remains authoritative; never silently truncate 101 rows to 100.
    try:
        plan = planner.plan(planner.load_observations(raw), "main")
    except (ValueError, KeyError, TypeError):
        raise ObservationError("pr_observation_invalid") from None
    if plan.get("mode") != "plan_only" or plan.get("write_authorized") is not False:
        raise ObservationError("planner_authority_changed")
    receipt["pr_inventory"].update(state="complete", complete=True, count=len(inventory))
    try:
        ci = intake.inspect(get, "pelican-bench")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        ci = {}
    if not isinstance(ci, dict):
        ci = {}
    if (
        ci.get("state") != "observed"
        or ci.get("repository") != REPOSITORY
        or type(ci.get("repository_id")) is not int
        or ci["repository_id"] != REPOSITORY_ID
        or any(
            ci.get(key) is not False
            for key in (
                "write_authorized",
                "rerun_authorized",
                "merge_authorized",
                "repair_verified",
                "all_checks_green_verified",
                "continuation_write_authorized",
            )
        )
        or not isinstance(ci.get("subjects"), list)
    ):
        receipt["holds"].append("ci_observation_unavailable")
        ci = {"subjects": [], "enumeration_complete": False}
    receipt["ci_inventory_complete"] = ci.get("enumeration_complete") is True
    if not receipt["ci_inventory_complete"]:
        receipt["holds"].append("ci_inventory_incomplete")
    tasks = []
    for row in plan["pull_requests"]:
        binding, subject = ci_binding(row, ci["subjects"])
        observation = {
            "number": row["number"],
            "head_sha": row["head_sha"],
            "base_sha": row["base_sha"],
            "disposition": row["disposition"],
            "ci_binding": binding,
            "diagnostics": run_diagnostics(subject, intake) if subject else [],
            "applicable_checks_complete": False,
        }
        receipt["pull_requests"].append(observation)
        if (
            row["disposition"] not in TASK_CLASSES
            or subject is None
            or not receipt["ci_inventory_complete"]
        ):
            continue
        task_class = (
            "ci_coverage_inspection"
            if binding == "no_exact_run_seen"
            else TASK_CLASSES[row["disposition"]]
        )
        task = {
            "repository": REPOSITORY,
            "repository_id": REPOSITORY_ID,
            "source_revision": source_revision,
            "standards_revision": config["standards"]["revision"],
            "number": row["number"],
            "head_sha": row["head_sha"],
            "base_sha": row["base_sha"],
            "disposition": row["disposition"],
            "task_class": task_class,
            "ci_binding": binding,
            **authority(),
        }
        task["task_id"] = hashlib.sha256(encode(task)).hexdigest()
        tasks.append(task)
    for subject in ci["subjects"]:
        if (
            isinstance(subject, dict)
            and subject.get("kind") == "branch"
            and subject.get("ref") == "main"
            and subject.get("head_sha") == source_revision
            and subject.get("refs_stable") is True
            and subject.get("historical_only") is False
        ):
            receipt["default_branch_diagnostics"] = run_diagnostics(subject, intake)
            break
    # A changed default branch invalidates this collector's trusted source binding.
    live_identity(get, source_revision)
    receipt["state"] = "held" if receipt["holds"] else "observed"
    priorities = {
        name: index for index, name in enumerate(("ci_coverage_inspection", *TASK_CLASSES.values()))
    }
    tasks.sort(key=lambda task: (priorities[task["task_class"]], task["number"]))
    return receipt, queue_document(config, receipt, tasks[: config["agent"]["max_prs_per_run"]])


def encode(value: Any) -> bytes:
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    if len(raw) > MAX_ARTIFACT_BYTES:
        raise ObservationError("artifact_budget")
    return raw


def write_artifacts(directory: Path, receipt: dict[str, Any], queue: dict[str, Any]) -> None:
    payloads = [
        ("maintenance-receipt.json", encode(receipt)),
        ("agent-work-queue.json", encode(queue)),
    ]
    directory.mkdir(parents=True, exist_ok=True)
    for name, raw in payloads:
        with tempfile.NamedTemporaryFile(
            dir=directory, prefix=".maintenance-", delete=False
        ) as output:
            staging = Path(output.name)
            output.write(raw)
        try:
            staging.replace(directory / name)
        finally:
            staging.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--standards-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/repository-maintenance"))
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    config = None
    source_revision = None
    try:
        with (root / ".github/repository-maintenance.json").open("rb") as stream:
            config = validate_config(decode_json(stream.read(65537), 65536))
        source_revision = local_revision(root)
        planner, intake = load_standards(args.standards_root, config["standards"]["revision"])
        if args.validate_only:
            print("MAINTENANCE_CONFIGURATION_OK")
            return 0
        if run_bounded(
            [
                "git",
                "status",
                "--porcelain",
                "--untracked-files=all",
                "--",
                "scripts/repository_maintenance.py",
                ".github/repository-maintenance.json",
            ],
            cwd=root,
        ):
            raise ObservationError("consumer_source_changed")
        receipt, queue = collect(config, source_revision, planner, intake, intake.get_public)
        code = 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        # Keep provider and subprocess prose out of logs and public artifacts.
        print("Repository maintenance observation unavailable; no action was authorized.")
        receipt = base_receipt(config, source_revision)
        receipt["holds"] = [
            str(error) if isinstance(error, ObservationError) else "observation_unavailable"
        ]
        queue = queue_document(config, receipt, [])
        code = 1
    write_artifacts(args.output_dir, receipt, queue)
    print(f"Repository maintenance: {receipt['state']}; {len(queue['tasks'])} unexecuted handoffs.")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
