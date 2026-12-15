#!/usr/bin/env python3
"""Build and seal four public cycling settings across SVG, Three.js and Blender.

Only reviewed reference programs run here. Video bundles retain linked static
views; they are not independent model attempts or live application qualification.
"""

from __future__ import annotations

import argparse
import json
import subprocess  # nosec B404
import sys
from pathlib import Path
from typing import Any

from pelicanbench.cycling import record_cycling_bundle
from pelicanbench.io import file_hash, read_json, write_json

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "benchmark/experiments/cycling-context-v1.json"
VIEWER = ROOT / "web/scene-renderer/cycling-cli.mjs"
BLENDER_FIXTURE = ROOT / "scripts/build_blender_cycling_fixture.py"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", default="node")
    parser.add_argument("--blender", default="blender")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("output already exists; use a fresh directory to retain previous attempts")
    output = args.output.resolve()
    output.mkdir(parents=True)
    scenarios = [item["scenario_id"] for item in read_json(CATALOGUE)["scenarios"]]
    steps: list[dict[str, Any]] = []
    receipts: list[dict[str, Any]] = []

    def run(label: str, command: list[str]) -> bool:
        try:
            completed = subprocess.run(  # nosec B603
                command, cwd=ROOT, capture_output=True, text=True, timeout=600, check=False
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

    produced = {
        "svg": run(
            "svg-reference",
            [
                sys.executable,
                str(ROOT / "scripts/build_cycling_svg_fixtures.py"),
                "--output",
                str(output / "svg"),
            ],
        ),
        "threejs": run(
            "threejs-reference",
            [args.node, str(VIEWER), "reference", "--out", str(output / "threejs")],
        ),
    }
    produced["blender"] = run(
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
            "--context-root",
            str(output / "threejs"),
        ],
    )
    for producer, condition, application, native in (
        ("svg", "svg-code", "SVG/CairoSVG", "scene.svg"),
        ("threejs", "threejs-video", "Three.js", "scene.mjs"),
        ("blender", "blender-bpy-video-reference", "Blender", "scene.blend"),
    ):
        for scenario in scenarios:
            bundle = output / producer / scenario
            label = f"{producer}-{scenario}"
            succeeded = produced[producer]
            if producer != "svg" and succeeded:
                succeeded = run(
                    f"capture-{label}",
                    [
                        args.node,
                        str(VIEWER),
                        "render",
                        "--trusted-fixture",
                        "--input",
                        str(bundle / "scene.glb"),
                        "--animation",
                        str(bundle / "animation.glb"),
                        "--out",
                        str(bundle),
                    ],
                )
            bundle.mkdir(parents=True, exist_ok=True)
            metadata_path = bundle / "fixture-metadata.json"
            runtime = {
                "application": application,
                "application_version": "unavailable-producer-failed-before-metadata",
                "control_method": "trusted-reference-code",
                "capture_method": "not-captured",
            }
            for path, prefix in (
                (metadata_path, ""),
                (bundle / "render-metadata.json", "renderer_"),
                (bundle / "video-metadata.json", "video_"),
            ):
                if path.is_file():
                    try:
                        metadata = read_json(path)
                        runtime.update(
                            {f"{prefix}{key}": value for key, value in metadata["runtime"].items()}
                        )
                    except (OSError, ValueError, TypeError, KeyError):
                        succeeded = False
            runtime.update(
                {
                    "pilot_source_sha256": file_hash(Path(__file__)),
                    "catalogue_sha256": file_hash(CATALOGUE),
                }
            )
            declaration: dict[str, Any] = {
                "schema_version": "0.1.0",
                "experiment_id": "pelican-cycling-context/0.1",
                "scenario_id": scenario,
                "media_stage": "static-2d" if producer == "svg" else "video-3d",
                "condition_id": condition,
                "attempt_id": label,
                "attempt_status": "success" if succeeded else "failed",
                "evidence_kind": "reference-fixture",
                "runtime": runtime,
            }
            if producer != "svg":
                # Retain the intended fixed capture policy even when no frame was produced.
                declaration["video"] = {}
            if succeeded:
                declaration["native_path"] = native
                if producer == "svg":
                    declaration.update(
                        {"exchange_path": "scene.svg", "preview_path": "preview.png"}
                    )
                else:
                    declaration.update(
                        {
                            "exchange_path": "scene.glb",
                            "validator_report_path": "validator-report.json",
                            "render_metadata_path": "render-metadata.json",
                            "view_paths": [
                                f"view-{azimuth:03d}.png" for azimuth in (45, 135, 225, 315)
                            ],
                            "video": {
                                "animation_path": "animation.glb",
                                "validator_report_path": "animation-validator-report.json",
                                "frames": [f"frames/frame-{index:04d}.png" for index in range(48)],
                                "movie_path": "video.mp4",
                                "ffprobe_report_path": "ffprobe-report.json",
                                "metadata_path": "video-metadata.json",
                            },
                        }
                    )
            else:
                declaration["error"] = (
                    "Reference production or capture failed; inspect retained logs"
                )
                log_name = (
                    f"capture-{label}"
                    if produced[producer] and producer != "svg"
                    else f"{producer}-reference"
                )
                log = output / "logs" / f"{log_name}.txt"
                if log.is_file():
                    (bundle / "attempt-error.txt").write_bytes(log.read_bytes())
            write_json(output / "declarations" / f"{label}.json", declaration)
            try:
                receipt = record_cycling_bundle(bundle, declaration)
                value = receipt.model_dump(mode="json")
            except (OSError, ValueError) as exc:
                # Retain the declaration and files for diagnosis even when intake itself fails.
                value = {
                    "attempt_id": label,
                    "attempt_status": "unreadable",
                    "valid": False,
                    "errors": [str(exc)],
                    "application_qualified": False,
                    "empirical_claim_permitted": False,
                }
            write_json(output / "receipts" / f"{label}.json", value)
            receipts.append(value)
            print(f"seal-{label}: {'passed' if value['valid'] else 'failed'}", flush=True)
    replays: list[dict[str, Any]] = []
    # A bounded replay of one setting per 3D producer checks actual capture and
    # encoding. This does not claim cross-runtime pixel identity.
    for producer in ("threejs", "blender"):
        label = f"{producer}-beach-footpath"
        original = output / producer / "beach-footpath"
        original_receipt = next(item for item in receipts if item["attempt_id"] == label)
        if not original_receipt["valid"] or original_receipt["attempt_status"] != "success":
            continue
        replay = output / "replays" / producer
        captured = run(
            f"replay-{label}",
            [
                args.node,
                str(VIEWER),
                "render",
                "--trusted-fixture",
                "--input",
                str(original / "scene.glb"),
                "--animation",
                str(original / "animation.glb"),
                "--out",
                str(replay),
            ],
        )
        paths = [f"view-{angle:03d}.png" for angle in (45, 135, 225, 315)]
        paths += [f"frames/frame-{index:04d}.png" for index in range(48)]
        paths.append("video.mp4")
        comparisons = [
            {
                "path": path,
                "original_sha256": file_hash(original / path),
                "replay_sha256": file_hash(replay / path) if (replay / path).is_file() else None,
            }
            for path in paths
        ]
        replays.append(
            {
                "producer": producer,
                "scenario_id": "beach-footpath",
                "same_runtime_only": True,
                "passed": captured
                and all(item["original_sha256"] == item["replay_sha256"] for item in comparisons),
                "comparisons": comparisons,
            }
        )
    passed = (
        len(receipts) == 12
        and all(step["returncode"] == 0 for step in steps)
        and all(receipt["valid"] and receipt["attempt_status"] == "success" for receipt in receipts)
        and len(replays) == 2
        and all(replay["passed"] for replay in replays)
    )
    summary = {
        "schema_version": "0.1.0",
        "experiment_id": "pelican-cycling-context/0.1",
        "evidence_kind": "reference-fixture",
        "passed": passed,
        "evidence_level": "E2" if passed else "E1",
        "expected_bundles": 12,
        "recorded_bundles": len(receipts),
        "primary_model_cells_executed": 0,
        "static_views_are_linked_derivatives": True,
        "empirical_claim_permitted": False,
        "application_qualified": False,
        "steps": steps,
        "receipts": receipts,
        "capture_replays": replays,
    }
    write_json(output / "pilot-receipt.json", summary)
    print(json.dumps({"passed": passed, "bundles": len(receipts), "output": str(output)}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
