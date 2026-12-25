#!/usr/bin/env python3
"""Run a private T07 analysis from an independently reviewed input manifest."""

from __future__ import annotations

import argparse
import importlib.metadata
import os
import sys
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pelicanbench.calibration_analysis import (  # ruff: ignore[module-import-not-at-top-of-file]
    analyse_calibration_bundle,
    opaque_source_ids,
)
from pelicanbench.human_study_exchange import (  # ruff: ignore[module-import-not-at-top-of-file]
    _hash,
    _object,
    validate_human_calibration_returns,
)
from pelicanbench.io import (  # ruff: ignore[module-import-not-at-top-of-file]
    content_hash,
    file_hash,
    read_json,
    read_jsonl,
    write_json,
)
from pelicanbench.judge_drift import (  # ruff: ignore[module-import-not-at-top-of-file]
    analyse_judge_drift,
)
from pelicanbench.protocol import (  # ruff: ignore[module-import-not-at-top-of-file]
    verify_study_protocol,
)
from pelicanbench.semantic import (  # ruff: ignore[module-import-not-at-top-of-file]
    CalibrationEvidenceFile,
)

REQUIRED_FILES = {"preparation_manifest", "returns", "panel", "canaries", "analysis_plan"}
OPTIONAL_FILES = {
    "judge_observations",
    "baseline_judges",
    "atomic_outcomes",
    "atomic_tasks",
    "artifact_contexts",
}
SOURCES = (
    "src/pelicanbench/calibration_analysis.py",
    "src/pelicanbench/calibration_effects.py",
    "src/pelicanbench/judge_drift.py",
    "src/pelicanbench/judge_calibration.py",
    "src/pelicanbench/human_study.py",
    "src/pelicanbench/human_study_exchange.py",
    "src/pelicanbench/human_eval.py",
    "src/pelicanbench/semantic.py",
    "src/pelicanbench/crossed_candidate.py",
    "src/pelicanbench/crossed_scalable.py",
    "scripts/analyse_t07_calibration.py",
)


def run(
    manifest_path: Path, *, expected_manifest_hash: str, output_directory: Path
) -> dict[str, Any]:
    """Integrity is checked before reading ratings; admission never implies promotion."""
    if output_directory.exists():
        raise ValueError("analysis output already exists; use a new private directory")
    if not 0 < manifest_path.stat().st_size <= 1_000_000:
        raise ValueError("analysis manifest exceeds its nonempty 1 MB bound")
    if file_hash(manifest_path) != _hash(expected_manifest_hash, "expected_manifest_hash"):
        raise ValueError("analysis manifest differs from its independently retained digest")
    manifest = _object(read_json(manifest_path), "analysis manifest")
    fields = {
        "schema_version",
        "evidence_context",
        "decision",
        "protocol_sha256",
        "governance_sha256",
        "files",
    }
    if (
        not fields <= manifest.keys()
        or manifest.keys() - fields - {"baseline_protocol_sha256"}
        or manifest["schema_version"] != "pelicanbench.t07-input.v1"
    ):
        raise ValueError("unsupported T07 input manifest schema")
    context = manifest["evidence_context"]
    if context not in {"synthetic-validation", "admitted-existing-observations"}:
        raise ValueError("only synthetic validation or admitted existing observations are accepted")
    decision = _object(manifest["decision"], "admission decision")
    if context == "admitted-existing-observations":
        if os.environ.get("GITHUB_ACTIONS"):
            raise ValueError("empirical/private ratings must not run on GitHub Actions")
        if decision.get("status") != "approved-existing-observations-analysis":
            raise ValueError("existing observations require an independent admission decision")
        if not isinstance(decision.get("reviewer"), str) or not decision["reviewer"].strip():
            raise ValueError("admission decision requires its responsible reviewer")
        reviewed_at = datetime.fromisoformat(decision["reviewed_at"])
        if reviewed_at.utcoffset() is None:
            raise ValueError("admission decision time requires a timezone")
    elif decision != {"status": "synthetic-validation-only"}:
        raise ValueError("synthetic input cannot carry an empirical admission decision")

    files = _object(manifest["files"], "input file inventory")
    if not files.keys() >= REQUIRED_FILES or files.keys() - REQUIRED_FILES - OPTIONAL_FILES:
        raise ValueError("input manifest has missing or unexpected file bindings")
    if "baseline_judges" in files:
        if "judge_observations" not in files or "baseline_protocol_sha256" not in manifest:
            raise ValueError(
                "drift requires both judge batches and a separate baseline protocol binding"
            )
        _hash(manifest["baseline_protocol_sha256"], "baseline_protocol_sha256")
    elif "baseline_protocol_sha256" in manifest:
        raise ValueError("baseline protocol requires baseline observations")
    root = manifest_path.resolve().parent
    paths = {}
    for name, raw in files.items():
        evidence = CalibrationEvidenceFile.model_validate(raw)
        relative = Path(evidence.path)
        source = root / relative
        if (
            relative.is_absolute()
            or ".." in relative.parts
            or any(
                (root / Path(*relative.parts[:index])).is_symlink()
                for index in range(1, len(relative.parts) + 1)
            )
        ):
            raise ValueError("input bindings must remain inside the private input directory")
        if not source.is_file() or not 0 < source.stat().st_size <= 64_000_000:
            raise ValueError("input file is missing, empty or exceeds the 64 MB bound")
        if source.stat().st_size != evidence.bytes or file_hash(source) != evidence.sha256:
            raise ValueError("input file differs from the reviewed manifest")
        paths[name] = source

    protocol = verify_study_protocol(ROOT, ROOT / "benchmark/protocol/v1-study-lock.json")
    if not protocol.valid:
        raise ValueError("the frozen repository protocol does not verify")
    plan = _object(read_json(paths["analysis_plan"]), "analysis plan")
    if plan.get("schema_version") != "pelicanbench.t07-analysis-plan.v1":
        raise ValueError("unsupported T07 analysis plan")
    bundle = paths["preparation_manifest"].parent
    returns = read_jsonl(paths["returns"])
    validate_human_calibration_returns(
        returns,
        bundle_directory=bundle,
        expected_manifest_hash=files["preparation_manifest"]["sha256"],
    )
    restricted = read_json(bundle / "restricted/study-plan.json")
    if context == "synthetic-validation" and not restricted["study_id"].startswith(
        ("fixture", "synthetic")
    ):
        raise ValueError("synthetic mode requires an explicitly synthetic study identity")
    for name in ("protocol", "governance"):
        expected = _hash(manifest[name + "_sha256"], name)
        if restricted["authority_bindings"][name]["sha256"] != expected:
            raise ValueError("study authority differs from the reviewed analysis scope")
    draws = plan.get("crossed_bootstrap_draws")
    if type(draws) is not int or not (draws == 0 or 19 <= draws <= 1999):
        raise ValueError("crossed bootstrap requires zero or 19..1999 draws")
    shift = plan.get("maximum_absolute_shift")
    if isinstance(shift, bool) or not isinstance(shift, (int, float)) or not 0 < shift <= 1:
        raise ValueError("drift tolerance must be within (0,1]")

    source_hashes = {name: file_hash(ROOT / name) for name in SOURCES}
    options = {
        name: read_jsonl(paths[name])
        for name in OPTIONAL_FILES - {"baseline_judges"}
        if name in paths
    }
    report = analyse_calibration_bundle(
        returns,
        bundle_directory=bundle,
        expected_manifest_hash=files["preparation_manifest"]["sha256"],
        panel=read_json(paths["panel"]),
        canary_manifest=read_json(paths["canaries"]),
        bootstrap_samples=plan["bootstrap_samples"],
        crossed_bootstrap_draws=draws,
        seed=plan["seed"],
        **options,
    )
    if "baseline_judges" in paths:
        baseline = read_jsonl(paths["baseline_judges"])
        selected = {item["candidate"]["artifact_id"] for item in restricted["design"]["selections"]}
        artifacts = {
            item["artifact_id"]: item for item in restricted["artifact_manifest"]["artifacts"]
        }
        for row in baseline:
            artifact = artifacts.get(row.get("artifact_id"))
            if (
                artifact is None
                or row["artifact_id"] not in selected
                or row.get("task_id") != artifact["task_id"]
                or row.get("render_hash") != artifact["sha256"]
            ):
                raise ValueError("baseline judge observation differs from the selected task/render")
        report["drift"] = analyse_judge_drift(
            baseline,
            options["judge_observations"],
            read_json(paths["panel"]),
            read_json(paths["canaries"]),
            baseline_protocol_hash=manifest["baseline_protocol_sha256"],
            current_protocol_hash=manifest["protocol_sha256"],
            bootstrap_samples=plan["bootstrap_samples"],
            seed=plan["seed"],
            maximum_absolute_shift=shift,
        )
    else:
        report["drift"] = {
            "status": "unavailable",
            "reason": "baseline-judge-observations-required",
        }
    report["evidence_context"] = context
    report["analysis_admission_verified"] = context == "admitted-existing-observations"
    report["analysis_manifest_hash"] = expected_manifest_hash
    report["analysis_plan_hash"] = file_hash(paths["analysis_plan"])
    report["input_files"] = {
        name: {"sha256": files[name]["sha256"], "bytes": files[name]["bytes"]}
        for name in sorted(files)
    }
    if source_hashes != {name: file_hash(ROOT / name) for name in SOURCES}:
        raise ValueError("analysis source changed during execution")
    report["source_files"] = source_hashes
    report["environment_lock_hash"] = file_hash(ROOT / "uv.lock")
    report["protocol_lock_hash"] = file_hash(ROOT / "benchmark/protocol/v1-study-lock.json")
    report["runtime"] = {
        "python": sys.version.split()[0],
        "numpy": importlib.metadata.version("numpy"),
    }
    report.pop("report_hash")
    if "drift" in report:
        report["drift"] = opaque_source_ids(report["drift"])
    report["report_hash"] = content_hash(report)
    # Publication is a separate reviewed action. Atomic writes start mode 0600.
    output_directory.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".t07-analysis-", dir=output_directory.parent) as directory:
        staged = Path(directory) / "report"
        staged.mkdir(mode=0o700)
        write_json(staged / "calibration-report.json", report)
        staged.replace(output_directory)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--expected-manifest-hash", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = run(
            args.manifest,
            expected_manifest_hash=args.expected_manifest_hash,
            output_directory=args.output,
        )
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(2, f"T07_ANALYSIS_REFUSED: {error}\n")
    print(f"T07_ANALYSIS_RECORDED {report['report_hash']} empirical_release_claim_permitted=false")


if __name__ == "__main__":
    main()
