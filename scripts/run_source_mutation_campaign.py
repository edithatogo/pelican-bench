#!/usr/bin/env python3
"""Bounded source mutations with intact decorators and witnessed behavioral failures.

This supplementary lane neither invokes nor changes the native mutmut campaign.
Only isolated copies of explicitly hashed public source and tests are executed.
"""

from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
import os
import re
import signal
import subprocess  # nosec B404 # Bounded reviewed children in run_trial.
import sys
import tempfile
import time
from collections import Counter
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

MAX_CASES = 64
MAX_INPUT_BYTES = 8_000_000
MAX_LOG_BYTES = 1_000_000
ROOT = Path(__file__).resolve().parents[1]


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _method(tree: ast.Module, name: str) -> ast.FunctionDef | ast.AsyncFunctionDef:
    nodes = tree.body
    parts = name.split(".")
    for index, part in enumerate(parts):
        matches = [node for node in nodes if getattr(node, "name", None) == part]
        if len(matches) != 1:
            raise ValueError(f"expected one function body: {name}")
        node = matches[0]
        if index < len(parts) - 1:
            if not isinstance(node, ast.ClassDef):
                raise ValueError("only module functions and declared class methods are supported")
            nodes = node.body
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return node
    raise ValueError(f"not a function body: {name}")


def patch_source(source: str, qualified_name: str, before: str, after: str) -> str:
    """Replace one body expression while keeping every header/decorator/API intact."""
    tree = ast.parse(source)
    method = _method(tree, qualified_name)
    encoded = source.encode("utf-8")
    lines = encoded.splitlines(keepends=True)
    first, last = method.body[0], method.body[-1]
    start = sum(map(len, lines[: first.lineno - 1])) + first.col_offset
    end = sum(map(len, lines[: last.end_lineno - 1])) + last.end_col_offset
    body = encoded[start:end]
    needle, replacement = before.encode("utf-8"), after.encode("utf-8")
    if not needle or needle == replacement or body.count(needle) != 1:
        raise ValueError("mutation must replace exactly one nonempty, changed body site")
    changed = (encoded[:start] + body.replace(needle, replacement, 1) + encoded[end:]).decode(
        "utf-8"
    )
    try:
        changed_tree = ast.parse(changed)
        original_skeleton = copy.deepcopy(tree)
        changed_skeleton = copy.deepcopy(changed_tree)
        _method(original_skeleton, qualified_name).body = [ast.Pass()]
        _method(changed_skeleton, qualified_name).body = [ast.Pass()]
        if ast.dump(original_skeleton) != ast.dump(changed_skeleton):
            raise ValueError("mutation changed code outside the target body")
    except SyntaxError as error:
        raise ValueError("mutation is not valid Python") from error
    return changed


def _valid_execution(trial: dict) -> bool:
    calls = trial.get("calls", [])
    selected = trial.get("selected_tests", [])
    return bool(
        trial.get("import_verified") is True
        and trial.get("target_sha256_verified") is True
        and not trial.get("collection_errors")
        and not trial.get("non_call_failures")
        and not trial.get("output_limit_exceeded")
        and selected
        and len(selected) == len(set(selected))
        and Counter(call["nodeid"] for call in calls) == Counter(selected)
        and all(call["outcome"] in {"passed", "failed"} for call in calls)
        and any(call.get("target_calls", 0) > 0 for call in calls)
    )


def classify(baseline: dict, trial: dict) -> str:
    """A test failure is a kill only after a successful, witnessed baseline."""
    if (
        baseline.get("returncode") != 0
        or baseline.get("timed_out")
        or not _valid_execution(baseline)
        or any(call["outcome"] != "passed" for call in baseline["calls"])
    ):
        return "baseline-failed"
    if trial.get("timed_out"):
        return "timeout"
    if not _valid_execution(trial) or set(trial["selected_tests"]) != set(
        baseline["selected_tests"]
    ):
        return "infrastructure-error"
    failures = [call for call in trial["calls"] if call["outcome"] == "failed"]
    if (
        trial.get("returncode") == 1
        and failures
        and all(call.get("target_calls", 0) > 0 for call in failures)
    ):
        return "killed"
    if trial.get("returncode") == 0 and not failures:
        return "survived"
    return "infrastructure-error"


def _safe_relative(value: str) -> str:
    path = PurePosixPath(value)
    if (
        not isinstance(value, str)
        or not value
        or "\\" in value
        or path.is_absolute()
        or ".." in path.parts
        or path.as_posix() != value
    ):
        raise ValueError(f"not a canonical relative path: {value!r}")
    return value


def _read(root: Path, relative: str) -> bytes:
    relative = _safe_relative(relative)
    path = root / relative
    if any(part.is_symlink() for part in (path, *path.parents) if part != root.parent):
        raise ValueError(f"symlink input is not permitted: {relative}")
    if not path.is_file():
        raise ValueError(f"missing regular input: {relative}")
    return path.read_bytes()


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def read_plan(path: Path) -> dict:
    plan = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    if plan.get("schema_version") != "1.0.0":
        raise ValueError("unsupported source-mutation plan schema")
    cases = plan.get("cases")
    if not isinstance(cases, list) or not 1 <= len(cases) <= MAX_CASES:
        raise ValueError(f"campaign must contain 1..{MAX_CASES} explicit cases")
    identifiers = set()
    for case in cases:
        identifier = case.get("id", "")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", identifier) or identifier in identifiers:
            raise ValueError("case IDs must be safe and unique")
        identifiers.add(identifier)
        relative = _safe_relative(case["source"])
        if not relative.startswith("src/pelicanbench/") or not relative.endswith(".py"):
            raise ValueError("only pelicanbench Python source is eligible")
        if not re.fullmatch(r"[0-9a-f]{64}", case.get("source_sha256", "")):
            raise ValueError("every case requires an exact source hash")
        if case.get("expectation") not in {"killed", "survived"}:
            raise ValueError("every case requires an explicit expected classification")
        if case.get("group") not in {"native-survivor-recheck", "decorated-method"}:
            raise ValueError("case must keep native rechecks and decorated methods distinct")
        if not isinstance(case.get("tests"), list) or not case["tests"]:
            raise ValueError("explicit test selection is required")
        for selection in case["tests"]:
            test_path = _safe_relative(selection.split("::", 1)[0])
            if not test_path.startswith("tests/") or not test_path.endswith(".py"):
                raise ValueError("only explicit Python tests are eligible")
    return plan


def snapshot_inputs(root: Path, plan: dict) -> dict[str, bytes]:
    inputs = {}
    package = root / "src/pelicanbench"
    for path in sorted(package.rglob("*.py")):
        relative = path.relative_to(root).as_posix()
        inputs[relative] = _read(root, relative)
    for case in plan["cases"]:
        for selection in case["tests"]:
            relative = selection.split("::", 1)[0]
            inputs[relative] = _read(root, relative)
        if sha256(inputs[case["source"]]) != case["source_sha256"]:
            raise ValueError(f"source hash does not match reviewed plan: {case['id']}")
        patch_source(
            inputs[case["source"]].decode("utf-8"),
            case["target"],
            case["before"],
            case["after"],
        )
    if not inputs or len(inputs) > 512 or sum(map(len, inputs.values())) > MAX_INPUT_BYTES:
        raise ValueError("source/test snapshot exceeds bounded campaign inputs")
    return inputs


def decorated_inventory(inputs: dict[str, bytes], plan: dict) -> list[dict]:
    """Expose the selected and unselected class methods without inflating coverage."""
    inventory = []
    selected = {(case["source"], case["target"]) for case in plan["cases"]}
    paths = plan.get("inventory_sources", sorted({case["source"] for case in plan["cases"]}))
    for relative in paths:
        tree = ast.parse(inputs[_safe_relative(relative)].decode("utf-8"))
        for node in tree.body:
            if not isinstance(node, ast.ClassDef) or not node.decorator_list:
                continue
            methods = [
                f"{node.name}.{method.name}"
                for method in node.body
                if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            inventory.append(
                {
                    "source": relative,
                    "class": node.name,
                    "decorators": [ast.unparse(decorator) for decorator in node.decorator_list],
                    "declared_methods": methods,
                    "selected_methods": [
                        method for method in methods if (relative, method) in selected
                    ],
                    "unselected_methods": [
                        method for method in methods if (relative, method) not in selected
                    ],
                }
            )
    return inventory


def _stop_group(process: subprocess.Popen) -> None:
    try:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGKILL)
        elif process.poll() is None:
            process.kill()
    except ProcessLookupError:
        pass


def run_trial(
    inputs: dict[str, bytes],
    plugin: bytes,
    case: dict,
    *,
    source: bytes,
    retained: Path,
    workspace_parent: Path,
    timeout: float,
) -> dict:
    """Run one immutable snapshot, retaining a bounded log and call-phase witness."""
    retained.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="pb-source-mutation-", dir=workspace_parent) as temp:
        workspace = Path(temp).resolve()
        for relative, value in inputs.items():
            path = workspace / _safe_relative(relative)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source if relative == case["source"] else value)
        (workspace / "source_mutation_witness.py").write_bytes(plugin)
        (workspace / "pytest.ini").write_text("[pytest]\naddopts =\n", encoding="utf-8")
        target = workspace / case["source"]
        witness = retained.resolve() / "witness.json"
        log = retained / "pytest.log"
        environment = {
            key: os.environ[key]
            for key in ("PATH", "SYSTEMROOT", "LANG", "LC_ALL", "TMPDIR", "TEMP", "TMP")
            if key in os.environ
        }
        environment.update(
            {
                "PYTHONPATH": os.pathsep.join((str(workspace / "src"), str(workspace))),
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONNOUSERSITE": "1",
                "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
                "PB_SOURCE_MUTATION_TARGET": str(target),
                "PB_SOURCE_MUTATION_MODULE": case["source"][4:-3].replace("/", "."),
                "PB_SOURCE_MUTATION_QUALNAME": case["target"],
                "PB_SOURCE_MUTATION_SHA256": sha256(source),
                "PB_SOURCE_MUTATION_WITNESS": str(witness),
            }
        )
        command = [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "--tb=short",
            "-c",
            "pytest.ini",
            "-p",
            "source_mutation_witness",
            "-p",
            "no:cacheprovider",
            *case["tests"],
        ]
        started = time.monotonic()
        timed_out, output_limit = False, False
        with log.open("wb") as stream:
            # Canonical test nodes, fixed interpreter/flags and a sanitized environment; no shell.
            process = subprocess.Popen(  # nosec B603
                command,
                cwd=workspace,
                env=environment,
                stdout=stream,
                stderr=subprocess.STDOUT,
                start_new_session=os.name == "posix",
            )
            try:
                while process.poll() is None:
                    if time.monotonic() - started >= timeout:
                        timed_out = True
                        break
                    if log.stat().st_size > MAX_LOG_BYTES:
                        output_limit = True
                        break
                    with suppress(subprocess.TimeoutExpired):
                        process.wait(timeout=0.05)
            finally:
                # Also stop descendants after an otherwise successful leader exit.
                _stop_group(process)
                process.wait()
        output_limit = output_limit or log.stat().st_size > MAX_LOG_BYTES
        if output_limit:
            with log.open("r+b") as stream:
                stream.truncate(MAX_LOG_BYTES)
        value = {}
        if witness.is_file():
            try:
                value = json.loads(witness.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                value = {}
        value.update(
            returncode=process.returncode,
            timed_out=timed_out,
            output_limit_exceeded=output_limit,
            elapsed_seconds=round(time.monotonic() - started, 4),
            source_sha256=sha256(source),
            log_sha256=sha256(log.read_bytes()),
            command=command,
        )
        (retained / "trial.json").write_text(
            json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        return value


def _write_receipt(path: Path, receipt: dict) -> None:
    path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run_campaign(
    root: Path,
    plan_path: Path,
    output: Path,
    workspace_parent: Path,
    *,
    timeout: float = 20.0,
    budget: float = 600.0,
) -> dict:
    if not 0 < timeout <= 60 or not 0 < budget <= 1800:
        raise ValueError("require per-trial timeout <=60s and total budget <=1800s")
    plan = read_plan(plan_path)
    inputs = snapshot_inputs(root, plan)
    plugin = _read(root, "scripts/source_mutation_witness.py")
    inventory = decorated_inventory(inputs, plan)
    output.mkdir(parents=True, exist_ok=False)
    workspace_parent.mkdir(parents=True, exist_ok=True)
    receipt_path = output / "receipt.json"
    receipt = {
        "schema_version": "1.0.0",
        "kind": "supplementary-source-mutation",
        "evidence_level": "E2",
        "native_mutmut_counts_unchanged": True,
        "started_at": datetime.now(UTC).isoformat(),
        "python": sys.version,
        "plan_sha256": sha256(plan_path.read_bytes()),
        "runner_sha256": sha256(Path(__file__).read_bytes()),
        "witness_plugin_sha256": sha256(plugin),
        "input_sha256": {path: sha256(value) for path, value in sorted(inputs.items())},
        "timeout_seconds": timeout,
        "budget_seconds": budget,
        "exclusions": plan.get("exclusions", []),
        "decorated_class_inventory": inventory,
        "cases": [dict(case, status="unattempted") for case in plan["cases"]],
        "complete": False,
    }
    _write_receipt(receipt_path, receipt)
    started = time.monotonic()
    baselines: dict[tuple, dict] = {}
    for case in receipt["cases"]:
        if time.monotonic() - started >= budget:
            break
        original = inputs[case["source"]]
        key = (case["source"], case["target"], tuple(case["tests"]))
        try:
            if key not in baselines:
                baseline_id = f"baseline-{len(baselines) + 1:02d}"
                baseline = run_trial(
                    inputs,
                    plugin,
                    case,
                    source=original,
                    retained=output / baseline_id,
                    workspace_parent=workspace_parent,
                    timeout=min(timeout, max(0.01, budget - (time.monotonic() - started))),
                )
                baselines[key] = {"id": baseline_id, "trial": baseline}
            baseline = baselines[key]
            case["baseline"] = baseline["id"]
            if classify(baseline["trial"], baseline["trial"]) == "baseline-failed":
                case["status"] = "baseline-failed"
                continue
            if time.monotonic() - started >= budget:
                break
            changed = patch_source(
                original.decode("utf-8"), case["target"], case["before"], case["after"]
            ).encode("utf-8")
            trial = run_trial(
                inputs,
                plugin,
                case,
                source=changed,
                retained=output / case["id"],
                workspace_parent=workspace_parent,
                timeout=min(timeout, max(0.01, budget - (time.monotonic() - started))),
            )
            (output / case["id"] / "mutated-source.py").write_bytes(changed)
            case["mutated_source_sha256"] = sha256(changed)
            case["trial"] = f"{case['id']}/trial.json"
            case["status"] = classify(baseline["trial"], trial)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            case["status"] = "infrastructure-error"
            case["error"] = f"{type(error).__name__}: {error}"
        finally:
            _write_receipt(receipt_path, receipt)
    receipt["counts"] = dict(sorted(Counter(case["status"] for case in receipt["cases"]).items()))
    receipt["group_counts"] = {
        group: dict(
            sorted(
                Counter(
                    case["status"] for case in receipt["cases"] if case["group"] == group
                ).items()
            )
        )
        for group in sorted({case["group"] for case in receipt["cases"]})
    }
    receipt["complete"] = all(case["status"] in {"killed", "survived"} for case in receipt["cases"])
    receipt["expectations_met"] = all(
        case["status"] == case["expectation"] for case in receipt["cases"]
    )
    receipt["finished_at"] = datetime.now(UTC).isoformat()
    receipt["elapsed_seconds"] = round(time.monotonic() - started, 4)
    receipt["canonical_targets_unchanged"] = all(
        _read(root, case["source"]) == inputs[case["source"]] for case in plan["cases"]
    )
    _write_receipt(receipt_path, receipt)
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plan", type=Path, default=ROOT / "benchmark/mutation/source-campaign-v1.json"
    )
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/source-mutation")
    parser.add_argument("--workspace-parent", type=Path, default=Path(tempfile.gettempdir()))
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--budget", type=float, default=600.0)
    arguments = parser.parse_args()
    receipt = run_campaign(
        ROOT,
        arguments.plan,
        arguments.output,
        arguments.workspace_parent,
        timeout=arguments.timeout,
        budget=arguments.budget,
    )
    print(
        json.dumps(
            {
                key: receipt[key]
                for key in ("counts", "group_counts", "complete", "expectations_met")
            }
        )
    )
    return (
        0
        if receipt["complete"]
        and receipt["expectations_met"]
        and receipt["canonical_targets_unchanged"]
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
