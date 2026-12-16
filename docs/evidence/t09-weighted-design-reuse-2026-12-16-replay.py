"""Compare the retained pre-change source with the GLS-reuse candidate in one runtime.

This is bounded numerical regression evidence, not a coverage qualification run.
The only in-memory source change redirects the retained REML module's import to
the retained scalable module; the source files themselves are preserved verbatim.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import runpy
import subprocess
import sys
import time
import types
from pathlib import Path
from typing import Any

import numpy as np

from pelicanbench import crossed_reml as current_reml
from pelicanbench.crossed_candidate import CrossedSpecification
from pelicanbench.io import canonical_json, file_hash

BASELINE_REVISION = "8b26bf77dafff0a82c8a5542e305f331d7f83811"


def retained_module(name: str, path: Path, *, redirect_scalable: bool = False) -> types.ModuleType:
    source = path.read_text()
    if redirect_scalable:
        old = "from .crossed_scalable import ("
        assert source.count(old) == 1
        source = source.replace(old, "from ._reuse_baseline_scalable import (")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    module.__package__ = "pelicanbench"
    sys.modules[name] = module
    exec(compile(source, str(path), "exec"), module.__dict__)
    return module


def specification(rows: list[Any], setting: str) -> CrossedSpecification:
    return CrossedSpecification(
        outcome_id=rows[0].outcome_id,
        assessment_kind=rows[0].assessment_kind,
        evaluator_artifact_interaction=setting == "repeated",
        target_interaction=("pelican", "bicycle") if setting == "target" else None,
    )


def numerical_values(value: Any) -> list[float]:
    if isinstance(value, bool):
        return []
    if isinstance(value, (float, int)):
        return [float(value)]
    if isinstance(value, dict):
        return [number for key in sorted(value) for number in numerical_values(value[key])]
    if isinstance(value, list):
        return [number for item in value for number in numerical_values(item)]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    if Path(current_reml.__file__).resolve() != root / "src/pelicanbench/crossed_reml.py":
        parser.error("the imported candidate must come from the requested editable source tree")
    args.output.mkdir(parents=True, exist_ok=False)
    original = args.output / "baseline"
    original.mkdir()
    expected_hashes = {}
    for name in ("crossed_scalable.py", "crossed_reml.py"):
        path = f"src/pelicanbench/{name}"
        payload = subprocess.check_output(["git", "show", f"{BASELINE_REVISION}:{path}"], cwd=root)
        (original / name).write_bytes(payload)
        expected_hashes[path] = "sha256:" + hashlib.sha256(payload).hexdigest()
    with (args.output / "baseline-source-hashes.json").open("x") as handle:
        json.dump(expected_hashes, handle, sort_keys=True, indent=2)
        handle.write("\n")
    retained_module("pelicanbench._reuse_baseline_scalable", original / "crossed_scalable.py")
    baseline = retained_module(
        "pelicanbench._reuse_baseline_reml", original / "crossed_reml.py", redirect_scalable=True
    )
    generators = runpy.run_path(str(root / "scripts/verify_crossed_scalable.py"))
    source_paths = (
        "src/pelicanbench/crossed_scalable.py",
        "src/pelicanbench/crossed_reml.py",
        "src/pelicanbench/crossed_candidate.py",
        "scripts/verify_crossed_candidate.py",
        "scripts/verify_crossed_scalable.py",
        "benchmark/qualification/t09-crossed-reml-plan.json",
        "benchmark/qualification/t09-reml-reference-requirements.txt",
    )
    source_hashes = {name: file_hash(root / name) for name in source_paths}
    lock_path = root / "benchmark/protocol/v1-study-lock.json"
    lock_hash = file_hash(lock_path)
    locked_files = json.loads(lock_path.read_text())["files"]
    protocol_hashes = {record["path"]: file_hash(root / record["path"]) for record in locked_files}
    matches_lock = all(
        protocol_hashes[record["path"]] == record["sha256"] for record in locked_files
    )
    cases = [
        (setting, 20261215 + index * 1000, 19)
        for index, setting in enumerate(generators["SETTINGS"])
    ]
    cases.extend(("repeated", seed, 0) for seed in (20263227, 20263245, 20263275))
    cases.append(("scale", 20269999, 19))
    records = []
    journal_path = args.output / "cases.jsonl"
    with journal_path.open("x") as journal:
        for index, (setting, seed, draws) in enumerate(cases):
            rows = (
                generators["scale_rows"](seed)
                if setting == "scale"
                else generators["simulation_rows"](root, seed, setting)[0]
            )
            spec = specification(rows, setting)
            reports = {}
            elapsed = {}
            hashes = {}
            filenames = {}
            for label, module in (("before", baseline), ("after", current_reml)):
                start = time.perf_counter()
                report = module.fit_crossed_reml(
                    rows, specification=spec, bootstrap_draws=draws, seed=seed + 1000000
                )
                elapsed[label] = time.perf_counter() - start
                encoded = (canonical_json(report) + "\n").encode()
                filename = f"{index:02d}-{setting}-{seed}-{label}.json"
                with (args.output / filename).open("xb") as handle:
                    handle.write(encoded)
                hashes[label] = "sha256:" + hashlib.sha256(encoded).hexdigest()
                filenames[label] = filename
                reports[label] = report
            before_numbers = numerical_values(reports["before"])
            after_numbers = numerical_values(reports["after"])
            record = {
                "index": index,
                "setting": setting,
                "seed": seed,
                "bootstrap_seed": seed + 1000000,
                "bootstrap_draws": draws,
                "observations": len(rows),
                "elapsed_seconds": elapsed,
                "reports": filenames,
                "report_sha256": hashes,
                "report_bytes_equal": hashes["before"] == hashes["after"],
                "numeric_fields_compared": len(before_numbers),
                "numeric_field_counts_equal": len(before_numbers) == len(after_numbers),
                "maximum_absolute_numeric_difference": float(
                    np.max(np.abs(np.asarray(before_numbers) - np.asarray(after_numbers)))
                ),
                "point_solver_records_equal": reports["before"]["solver"]
                == reports["after"]["solver"],
                "bootstrap_draw_records_equal": reports["before"]["bootstrap"]["draws"]
                == reports["after"]["bootstrap"]["draws"],
                "bootstrap_refits_before": reports["before"]["bootstrap"]["fitted"],
                "bootstrap_refits_after": reports["after"]["bootstrap"]["fitted"],
            }
            journal.write(canonical_json(record) + "\n")
            journal.flush()
            os.fsync(journal.fileno())
            records.append(record)
            print(
                canonical_json(
                    {
                        key: record[key]
                        for key in ("setting", "seed", "report_bytes_equal", "elapsed_seconds")
                    }
                ),
                flush=True,
            )
    unchanged = source_hashes == {name: file_hash(root / name) for name in source_paths}
    protocol_unchanged = lock_hash == file_hash(lock_path) and protocol_hashes == {
        record["path"]: file_hash(root / record["path"]) for record in locked_files
    }
    receipt = {
        "schema_version": "pelicanbench.t09-weighted-design-reuse-regression.v1",
        "work_date": "2026-12-16",
        "scope": "Bounded numerical/source regression, not a replacement coverage qualification",
        "candidate_version": current_reml.CANDIDATE_VERSION,
        "runtime": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": {
                name: importlib.metadata.version(name) for name in ("numpy", "scipy", "pydantic")
            },
            "openblas_num_threads": os.environ.get("OPENBLAS_NUM_THREADS"),
        },
        "baseline_revision": BASELINE_REVISION,
        "baseline_source_hashes": expected_hashes,
        "current_source_hashes": source_hashes,
        "source_unchanged_during_execution": unchanged,
        "baseline_import_redirection": "Retained REML import redirected in memory only to retained scalable module; original files preserved verbatim",
        "protocol": {
            "lock_sha256": lock_hash,
            "file_count": len(protocol_hashes),
            "matches_lock": matches_lock,
            "unchanged_during_execution": protocol_unchanged,
        },
        "cases": records,
        "all_report_bytes_equal": all(record["report_bytes_equal"] for record in records),
        "all_optimizer_records_equal": all(
            record["point_solver_records_equal"] and record["bootstrap_draw_records_equal"]
            for record in records
        ),
        "case_journal_sha256": file_hash(journal_path),
        "evidence_level": "E2",
        "confirmatory_eligible": False,
        "uncertainty_coverage_qualified": False,
        "empirical_release_claim_permitted": False,
        "prior_coverage_diagnostic_remains_failed": True,
    }
    receipt["passed"] = (
        receipt["all_report_bytes_equal"]
        and receipt["all_optimizer_records_equal"]
        and unchanged
        and matches_lock
        and protocol_unchanged
    )
    with (args.output / "receipt.json").open("x") as handle:
        json.dump(receipt, handle, sort_keys=True, indent=2)
        handle.write("\n")
    print(
        canonical_json({"receipt": str(args.output / "receipt.json"), "passed": receipt["passed"]}),
        flush=True,
    )
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
