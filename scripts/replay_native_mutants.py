#!/usr/bin/env python3
"""Replay exact native mutants with bounded, independent call-phase witnesses."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.metadata
import json
import math
import os
import re
import runpy
import shutil
import signal
import subprocess  # nosec B404
import sys
import tempfile
import time
from collections import Counter
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PINNED_MUTMUT = "3.7.0"
MAX_LOG_BYTES = 8 * 1024 * 1024
DEFAULT_MUTANTS = (
    "pelicanbench.adapters.xǁCallableAdapterǁgenerate__mutmut_2",
    "pelicanbench.adapters.xǁOpenAICompatibleAdapterǁgenerate__mutmut_101",
    "pelicanbench.adapters.xǁOpenAICompatibleAdapterǁgenerate__mutmut_185",
)


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def validate_request(
    names: list[str] | tuple[str, ...], *, repetitions: int, budget_seconds: float
) -> tuple[str, ...]:
    if not 1 <= len(names) <= 8 or len(set(names)) != len(names):
        raise ValueError("require one to eight unique exact mutant names")
    for name in names:
        module, separator, function = name.rpartition(".")
        if (
            not separator
            or not all(part.isidentifier() for part in module.split("."))
            or not function.isidentifier()
            or re.fullmatch(r"x.+__mutmut_[1-9][0-9]*", function) is None
        ):
            raise ValueError(f"require an exact generated mutant name, without patterns: {name}")
    if (
        not isinstance(repetitions, int)
        or isinstance(repetitions, bool)
        or not 1 <= repetitions <= 3
    ):
        raise ValueError("require one to three repetitions")
    if not math.isfinite(budget_seconds) or not 0 < budget_seconds <= 900:
        raise ValueError("require a finite positive total budget of at most 900 seconds")
    return tuple(names)


def _git(root: Path, *arguments: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(  # nosec B603 B607: fixed Git metadata commands
        ["git", "-c", "core.fsmonitor=false", *arguments],
        cwd=root,
        check=check,
        capture_output=True,
        timeout=30,
    )


def snapshot(root: Path) -> dict[str, str]:
    inventory = _git(root, "ls-files", "--stage", "--recurse-submodules", "-z").stdout
    inputs = {}
    for record in inventory.split(b"\0"):
        if not record:
            continue
        metadata, name = record.split(b"\t", 1)
        mode, _, stage = metadata.split()
        relative = Path(os.fsdecode(name))
        path = root / relative
        if (
            mode not in {b"100644", b"100755"}
            or stage != b"0"
            or relative.is_absolute()
            or ".." in relative.parts
            or ".git" in relative.parts
            or not path.is_file()
            or path.resolve() != path
        ):
            raise ValueError(f"require resolved tracked regular input: {relative}")
        inputs[relative.as_posix()] = sha256(path.read_bytes())
    if not inputs:
        raise ValueError("require a nonempty tracked input inventory")
    return dict(sorted(inputs.items()))


def _revision(root: Path, revision: str) -> str | None:
    result = _git(root, "rev-parse", "--verify", revision, check=False)
    return result.stdout.decode().strip() if result.returncode == 0 else None


def worker(request_path: Path) -> None:
    """Wrap the pinned boundary only inside this disposable diagnostic process."""
    from native_mutation_witness import NativeWitness, generated_target

    request = json.loads(request_path.read_text(encoding="utf-8"))
    selected = validate_request(request["mutants"], repetitions=1, budget_seconds=900)
    if importlib.metadata.version("mutmut") != PINNED_MUTMUT:
        raise ValueError(f"native witness requires mutmut {PINNED_MUTMUT}")
    workspace = Path(request["workspace"])
    retained = Path(request["retained"])
    engine = importlib.import_module("mutmut.__main__")
    original = engine.PytestRunner.execute_pytest

    def witnessed_execute(runner, params, **kwargs):
        active = os.environ.get("MUTANT_UNDER_TEST", "")
        if active in {"stats", "mutant_generation", "fail"} or "--collect-only" in params:
            return original(runner, params, **kwargs)
        if active and active not in selected:
            raise ValueError(f"refusing an unselected native mutant: {active}")
        targets = [
            generated_target(workspace, key, baseline=not active)
            for key in ((active,) if active else selected)
        ]
        for target in targets:
            generated = retained / "generated"
            generated.mkdir(exist_ok=True)
            (generated / f"{target['module_sha256']}.py").write_bytes(
                Path(target["expected_path"]).read_bytes()
            )
            (generated / f"{target['function_sha256']}.function.py").write_text(
                target["body"], encoding="utf-8"
            )
        witness = NativeWitness(targets, active)
        kwargs["plugins"] = [*kwargs.get("plugins", []), witness]
        returned = None
        raised = None
        try:
            returned = original(runner, params, **kwargs)
            return returned
        except BaseException as error:
            raised = error
            raise
        finally:
            name = sha256(active.encode()) if active else "baseline"
            write_json(retained / f"{name}.witness.json", witness.finish(returned, raised))

    engine.PytestRunner.execute_pytest = witnessed_execute
    previous = sys.argv
    sys.argv = [
        "run_mutation_campaign.py",
        "--root",
        request["root"],
        "--output",
        str(workspace),
        "--max-children",
        "1",
        *selected,
    ]
    try:
        runpy.run_path(
            str(Path(request["root"]) / "scripts/run_mutation_campaign.py"), run_name="__main__"
        )
    finally:
        sys.argv = previous
        engine.PytestRunner.execute_pytest = original


def _safe_witness(value: dict) -> bool:
    return bool(
        value
        and value.get("finished_after_pytest") is True
        and value.get("import_verified") is True
        and value.get("generated_function_verified") is True
        and value.get("calls")
        and not value.get("raised")
        and not value.get("non_call_failures")
        and not value.get("collection_errors")
        and value.get("truncated") is False
    )


def classify(baseline: dict, trial: dict, native_exit: int | None) -> str:
    if not (
        _safe_witness(baseline)
        and baseline.get("returned_exit_code") == baseline.get("pytest_exitstatus") == 0
        and all(call["outcome"] in {"passed", "skipped"} for call in baseline["calls"])
    ):
        return "baseline-failed"
    if not _safe_witness(trial):
        return "infrastructure-error"
    if native_exit == trial.get("returned_exit_code") == trial.get(
        "pytest_exitstatus"
    ) == 0 and all(call["outcome"] in {"passed", "skipped"} for call in trial["calls"]):
        return "survived"
    if native_exit == trial.get("returned_exit_code") == trial.get(
        "pytest_exitstatus"
    ) == 1 and any(
        call["outcome"] == "failed" and call["target_calls"] > 0 for call in trial["calls"]
    ):
        return "killed"
    return "unqualified-native-outcome"


def _stop_group(process: subprocess.Popen) -> None:
    with suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGKILL)


def _execute(command: list[str], cwd: Path, log: Path, remaining: float) -> dict:
    environment = os.environ.copy()
    for name in ("PYTHONPATH", "MUTANT_UNDER_TEST", "COVERAGE_RCFILE"):
        environment.pop(name, None)
    environment["PYTHONHASHSEED"] = "0"
    started = time.monotonic()
    timed_out = output_limit = False
    with log.open("wb") as stream:
        process = subprocess.Popen(  # nosec B603: current interpreter, exact bounded local worker
            command,
            cwd=cwd,
            env=environment,
            stdout=stream,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            while process.poll() is None:
                timed_out = time.monotonic() - started >= remaining
                output_limit = log.stat().st_size > MAX_LOG_BYTES
                if timed_out or output_limit:
                    break
                with suppress(subprocess.TimeoutExpired):
                    process.wait(timeout=0.05)
        finally:
            _stop_group(process)
            process.wait()
    output_limit = output_limit or log.stat().st_size > MAX_LOG_BYTES
    if output_limit:
        with log.open("r+b") as stream:
            stream.truncate(MAX_LOG_BYTES)
    return {
        "returncode": process.returncode,
        "timed_out": timed_out,
        "output_limit_exceeded": output_limit,
        "elapsed_seconds": round(time.monotonic() - started, 4),
        "command": command,
        "log_sha256": sha256(log.read_bytes()),
    }


def _load(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _collect(
    workspace: Path, retained: Path, output: Path, selected: tuple[str, ...], inputs: dict
) -> dict:
    ledger_dir = retained / "native-ledgers"
    ledger_dir.mkdir()
    outcomes: dict[str, Any] = {}
    for path in sorted((workspace / "mutants").rglob("*.py.meta")):
        destination = ledger_dir / path.relative_to(workspace / "mutants")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        entries = _load(path).get("exit_code_by_key", {})
        if outcomes.keys() & entries.keys():
            raise ValueError("duplicate native ledger keys")
        outcomes.update(entries)
    stats = workspace / "mutants/mutmut-stats.json"
    if stats.is_file():
        shutil.copyfile(stats, retained / "mutmut-stats.json")
    derived_coverage = workspace / "mutation-coverage.toml"
    if derived_coverage.is_file():
        shutil.copyfile(derived_coverage, retained / "mutation-coverage.toml")
    mismatch = [
        name
        for name, expected in inputs.items()
        if not (workspace / name).is_file() or sha256((workspace / name).read_bytes()) != expected
    ]
    baseline_path = retained / "baseline.witness.json"
    baseline = _load(baseline_path)
    mutants = []
    for name in selected:
        witness_path = retained / f"{sha256(name.encode())}.witness.json"
        witness = _load(witness_path)
        mutants.append(
            {
                "mutant": name,
                "native_exit_code": outcomes.get(name),
                "classification": classify(baseline, witness, outcomes.get(name)),
                "witness_path": witness_path.relative_to(output).as_posix(),
            }
        )
    unexpected = {
        name: code for name, code in outcomes.items() if code is not None and name not in selected
    }
    test_binding_errors = []
    for path in retained.glob("*.witness.json"):
        witness = _load(path)
        files = witness.get("selected_test_files", [])
        if [item.get("nodeid") for item in files] != witness.get("selected_tests"):
            test_binding_errors.append({"witness": path.name, "error": "test inventory mismatch"})
        for item in files:
            actual = Path(item["path"])
            try:
                relative = actual.relative_to(workspace)
                if relative.parts[0] == "mutants":
                    relative = Path(*relative.parts[1:])
            except ValueError:
                relative = Path("unbound-external-test")
            if inputs.get(relative.as_posix()) != item["sha256"]:
                test_binding_errors.append({"witness": path.name, "test": item})
    return {
        "mutants": mutants,
        "baseline_witness": baseline_path.relative_to(output).as_posix(),
        "canonical_input_mismatches": mismatch,
        "native_outcomes_outside_selection": unexpected,
        "selected_test_binding_errors": test_binding_errors,
        "native_ledger_entries": len(outcomes),
        "native_outcome_counts": dict(
            sorted(Counter(str(code) for code in outcomes.values()).items())
        ),
    }


def run_replay(
    root: Path,
    output: Path,
    workspace_parent: Path,
    *,
    mutants: list[str] | tuple[str, ...] = DEFAULT_MUTANTS,
    repetitions: int = 3,
    budget_seconds: float = 900,
) -> dict:
    selected = validate_request(mutants, repetitions=repetitions, budget_seconds=budget_seconds)
    if os.name != "posix":
        raise ValueError("the pinned native engine requires POSIX")
    root = root.resolve(strict=True)
    output = output.resolve()
    workspace_parent = workspace_parent.resolve()
    if root == output or root.is_relative_to(output):
        raise ValueError("evidence output must not contain the checkout")
    inputs = snapshot(root)
    for name in (
        "replay_native_mutants.py",
        "native_mutation_witness.py",
        "run_mutation_campaign.py",
    ):
        if f"scripts/{name}" not in inputs:
            raise ValueError(f"stage the diagnostic input before replay: scripts/{name}")
    for name in ("replay_native_mutants.py", "native_mutation_witness.py"):
        if sha256((Path(__file__).parent / name).read_bytes()) != inputs[f"scripts/{name}"]:
            raise ValueError(f"executed diagnostic differs from the selected checkout: {name}")
    if any((root / name).is_relative_to(output) for name in inputs):
        raise ValueError("evidence output must not contain a tracked input")
    output.mkdir(parents=True, exist_ok=False)
    workspace_parent.mkdir(parents=True, exist_ok=True)
    receipt = {
        "schema_version": "1.0.0",
        "kind": "bounded-native-mutation-replay",
        "evidence_level": "E2",
        "full_campaign": False,
        "native_ledger_rewritten": False,
        "source_commit": _revision(root, "HEAD"),
        "source_tree": _revision(root, "HEAD^{tree}"),
        "source_worktree_dirty": bool(_git(root, "status", "--porcelain").stdout),
        "input_sha256": inputs,
        "python": sys.version,
        "packages": dict(
            sorted(
                (distribution.metadata["Name"], distribution.version)
                for distribution in importlib.metadata.distributions()
            )
        ),
        "mutants": selected,
        "requested_repetitions": repetitions,
        "budget_seconds": budget_seconds,
        "max_children": 1,
        "python_hash_seed": "0",
        "started_at": datetime.now(UTC).isoformat(),
        "repetitions": [],
        "passed": False,
        "accepted_discrepancies": list(DEFAULT_MUTANTS),
    }
    receipt_path = output / "receipt.json"
    write_json(receipt_path, receipt)
    started = time.monotonic()
    for number in range(1, repetitions + 1):
        remaining = budget_seconds - (time.monotonic() - started)
        if remaining <= 0:
            break
        retained = output / f"repetition-{number:02d}"
        retained.mkdir()
        with tempfile.TemporaryDirectory(
            prefix="native-replay-", dir=workspace_parent
        ) as temporary:
            workspace = Path(temporary) / "project"
            request_path = retained / "request.json"
            write_json(
                request_path,
                {
                    "root": str(root),
                    "workspace": str(workspace),
                    "retained": str(retained),
                    "mutants": selected,
                },
            )
            command = [sys.executable, str(Path(__file__).resolve()), "--worker", str(request_path)]
            result = _execute(command, root, retained / "native.log", remaining)
            result.update(_collect(workspace, retained, output, selected, inputs))
        result["passed"] = bool(
            result["returncode"] in {0, 1}  # amendment 012: accepted retained discrepancies exit 1
            and not result["timed_out"]
            and not result["output_limit_exceeded"]
            and not result["canonical_input_mismatches"]
            and not result["native_outcomes_outside_selection"]
            and not result["selected_test_binding_errors"]
            and all(
                item["classification"] in {"killed", "survived"}
                or (
                    item["mutant"] in DEFAULT_MUTANTS
                    and item["classification"] == "unqualified-native-outcome"
                )
                for item in result["mutants"]
            )
        )
        receipt["repetitions"].append(result)
        write_json(receipt_path, receipt)
        if not result["passed"]:
            break
    receipt["source_inputs_unchanged"] = snapshot(root) == inputs
    receipt["complete"] = len(receipt["repetitions"]) == repetitions
    receipt["outcomes_repeatable"] = bool(receipt["repetitions"]) and all(
        [
            (item["mutant"], item["native_exit_code"], item["classification"])
            for item in repetition["mutants"]
        ]
        == [
            (item["mutant"], item["native_exit_code"], item["classification"])
            for item in receipt["repetitions"][0]["mutants"]
        ]
        for repetition in receipt["repetitions"]
    )
    receipt["passed"] = bool(
        receipt["complete"]
        and receipt["source_inputs_unchanged"]
        and receipt["outcomes_repeatable"]
        and all(item["passed"] for item in receipt["repetitions"])
    )
    receipt["finished_at"] = datetime.now(UTC).isoformat()
    receipt["elapsed_seconds"] = round(time.monotonic() - started, 4)
    receipt["artifact_sha256"] = {
        path.relative_to(output).as_posix(): sha256(path.read_bytes())
        for path in sorted(output.rglob("*"))
        if path.is_file() and path != receipt_path
    }
    write_json(receipt_path, receipt)
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, default=Path("artifacts/native-replay"))
    parser.add_argument("--workspace-parent", type=Path, default=Path(tempfile.gettempdir()))
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--budget-seconds", type=float, default=900)
    parser.add_argument("--mutant", action="append")
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    arguments = parser.parse_args()
    if arguments.worker is not None:
        worker(arguments.worker)
        return 0
    receipt = run_replay(
        arguments.root,
        arguments.output,
        arguments.workspace_parent,
        mutants=arguments.mutant if arguments.mutant is not None else DEFAULT_MUTANTS,
        repetitions=arguments.repetitions,
        budget_seconds=arguments.budget_seconds,
    )
    print(
        json.dumps(
            {
                key: receipt[key]
                for key in ("passed", "complete", "outcomes_repeatable", "full_campaign")
            }
        )
    )
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
