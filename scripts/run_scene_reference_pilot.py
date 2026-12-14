#!/usr/bin/env python3
"""Exercise checked-in 3D fixtures and seal their evidence; never run model source."""

from __future__ import annotations

import argparse
import json
import subprocess  # nosec B404
import sys
from pathlib import Path
from typing import Any

from pelicanbench.io import content_hash, file_hash, read_json, write_json

ROOT = Path(__file__).resolve().parents[1]
VIEWER = ROOT / "web/scene-renderer/cli.mjs"
BLENDER_FIXTURE = ROOT / "scripts/build_blender_scene_fixture.py"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", default="node")
    parser.add_argument("--blender", default="blender")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error("output already exists; use a fresh directory to retain previous attempts")
    output.mkdir(parents=True)
    steps: list[dict[str, Any]] = []
    receipts: list[dict[str, Any]] = []

    def run(label: str, command: list[str]) -> bool:
        try:
            completed = subprocess.run(  # nosec B603
                command, cwd=ROOT, capture_output=True, text=True, timeout=300, check=False
            )
            code, log = completed.returncode, completed.stdout + completed.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            code, log = 124, str(exc)
        log_path = output / "logs" / f"{label}.txt"
        log_path.parent.mkdir(exist_ok=True)
        log_path.write_text(log, encoding="utf-8")
        steps.append(
            {
                "step": label,
                "returncode": code,
                "log": log_path.relative_to(output).as_posix(),
                "log_sha256": file_hash(log_path),
            }
        )
        print(f"{label}: {'passed' if code == 0 else 'failed'}", flush=True)
        return code == 0

    run("threejs-smoke", [args.node, str(VIEWER), "smoke", "--out", str(output / "threejs")])
    blender_created = run(
        "blender-reference",
        [
            args.blender,
            "--background",
            "--factory-startup",
            "--threads",
            "1",
            "--python-exit-code",
            "1",
            "--python",
            str(BLENDER_FIXTURE),
            "--",
            "--output",
            str(output / "blender"),
        ],
    )
    variants = {
        "threejs": ("threejs-code", "scene.mjs", ("initial", "colour-edit", "planar-negative")),
        "blender": ("blender-bpy-reference", "scene.blend", ("initial", "colour-edit")),
    }
    for producer, (condition, native, names) in variants.items():
        for variant in names:
            bundle = output / producer / variant
            label = f"{producer}-{variant}"
            if producer == "blender" and blender_created:
                run(
                    f"render-{label}",
                    [
                        args.node,
                        str(VIEWER),
                        "render",
                        "--trusted-fixture",
                        "--input",
                        str(bundle / "scene.glb"),
                        "--out",
                        str(bundle),
                    ],
                )
            metadata_path = bundle / "fixture-metadata.json"
            if metadata_path.is_file():
                runtime = dict(read_json(metadata_path)["runtime"])
            else:
                bundle.mkdir(parents=True, exist_ok=True)
                runtime = {
                    "application": "Three.js" if producer == "threejs" else "Blender",
                    "application_version": "unavailable-producer-failed-before-metadata",
                    "control_method": "trusted-reference-code",
                    "capture_method": "not-captured",
                }
                log_label = "threejs-smoke" if producer == "threejs" else "blender-reference"
                (bundle / "producer-error.txt").write_text(
                    (output / "logs" / f"{log_label}.txt").read_text(encoding="utf-8"),
                    encoding="utf-8",
                )
            render_path = bundle / "render-metadata.json"
            if render_path.is_file():
                runtime.update(
                    {
                        f"renderer_{key}": value
                        for key, value in read_json(render_path)["runtime"].items()
                    }
                )
            runtime["pilot_harness_sha256"] = file_hash(Path(__file__))
            runtime["renderer_source_sha256"] = content_hash(
                {
                    name: file_hash(VIEWER.parent / name)
                    for name in ("cli.mjs", "viewer.mjs", "index.html", "package-lock.json")
                }
            )
            runtime["producer_source_sha256"] = file_hash(
                VIEWER.parent / "fixtures.mjs" if producer == "threejs" else BLENDER_FIXTURE
            )
            runtime_path = write_json(output / "runtime" / f"{label}.json", runtime)
            receipt_path = output / "receipts" / f"{label}.json"
            command = [
                sys.executable,
                "-m",
                "pelicanbench.cli",
                "scene",
                "record",
                "--bundle",
                str(bundle),
                "--runtime",
                str(runtime_path),
                "--condition",
                condition,
                "--attempt",
                label,
                "--evidence",
                "reference-fixture",
                "--receipt",
                str(receipt_path),
            ]
            if render_path.is_file():
                command.extend(
                    [
                        "--native",
                        native,
                        "--exchange",
                        "scene.glb",
                        "--validator-report",
                        "validator-report.json",
                    ]
                )
            else:
                command.extend(["--error", "Reference capture incomplete; inspect retained logs"])
            run(f"seal-{label}", command)
            if receipt_path.is_file():
                receipts.append(read_json(receipt_path))
    passed = (
        len(receipts) == 5
        and all(step["returncode"] == 0 for step in steps)
        and all(receipt["valid"] and receipt["attempt_status"] == "success" for receipt in receipts)
    )
    summary = {
        "schema_version": "0.1.0",
        "experiment_id": "pelican-four-stage/0.1",
        "evidence_kind": "reference-fixture",
        "passed": passed,
        "evidence_level": "E2" if passed else "E1",
        "expected_bundles": 5,
        "recorded_bundles": len(receipts),
        "empirical_claim_permitted": False,
        "application_qualified": False,
        "steps": steps,
        "receipts": receipts,
    }
    write_json(output / "pilot-receipt.json", summary)
    print(json.dumps({"passed": passed, "output": str(output), "bundles": len(receipts)}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
