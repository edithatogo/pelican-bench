#!/usr/bin/env python3
"""Freeze and capture the separate trusted T15 SVG-video reference fixtures.

This does not change static SVG acceptance or the primary experiment matrix.
The existing public, authored rider and setting are shared fixture lineage.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import runpy
import signal
import subprocess  # nosec B404
from pathlib import Path
from typing import Any

from pelicanbench.io import content_hash, file_hash, read_json, write_json

ROOT = Path(__file__).resolve().parents[1]
STATIC_PRODUCER = ROOT / "scripts/build_cycling_svg_fixtures.py"
CAPTURE = ROOT / "web/scene-renderer/svg-animation-cli.mjs"
CATALOGUE = ROOT / "benchmark/experiments/cycling-context-v1.json"
PROFILE = {
    "profile_id": "cycling-context-svg-video/0.1",
    "duration_seconds": 4,
    "fps": 12,
    "frame_count": 48,
    "width": 512,
    "height": 512,
    "view_box": "0 0 800 800",
    "time_rule": "t_i=i/12, i=0..47; endpoint 4s excluded",
    "camera_motion": "none",
    "shot_count": 1,
    "audio": "none",
    "capture": "one frozen SVG document, paused native SMIL timeline",
}


def animated_svg(scenario: str) -> tuple[str, str]:
    """Return a single original derivative and the unchanged static parent."""
    static = runpy.run_path(str(STATIC_PRODUCER))["context_svg"](scenario)
    animated = static.replace('width="800" height="800"', 'width="512" height="512"', 1)
    # The fixed setting stays still. This authored fixture translates a rigid
    # rider through a short segment; it is not a biomechanical or road model.
    vertical = 20 if scenario == "enduro-world-championships" else 0
    motion = (
        '<g id="reference-motion"><animateTransform attributeName="transform" '
        f'type="translate" from="-65 {-vertical}" to="65 {vertical}" '
        'begin="0s" dur="4s" repeatCount="1" fill="freeze" calcMode="linear"/>'
    )
    if animated.count('<g id="rider" ') != 1:
        raise ValueError("static fixture must contain exactly one rider")
    animated = animated.replace('<g id="rider" ', motion + '<g id="rider" ', 1)
    animated = animated.removesuffix("</svg>\n") + "</g></svg>\n"
    # Visible spokes provide a source-motion witness, without claiming contact
    # dynamics, crank coupling or correctly animated limbs.
    for wheel, center in (("rear-wheel", 180), ("front-wheel", 430)):
        pattern = rf'(<circle id="{wheel}"[^>]+/>)'
        matches = re.findall(pattern, animated)
        if len(matches) != 1:
            raise ValueError(f"static fixture must contain exactly one {wheel}")
        replacement = (
            f'<g id="{wheel}-rotation">{matches[0]}'
            f'<path d="M{center - 60} 350H{center + 60}M{center} 290V410" '
            'stroke="#51555b" stroke-width="3"/>'
            '<animateTransform attributeName="transform" type="rotate" '
            f'from="0 {center} 350" to="106.406447666 {center} 350" '
            'begin="0s" dur="4s" repeatCount="1" fill="freeze" calcMode="linear"/></g>'
        )
        animated = animated.replace(matches[0], replacement, 1)
    return animated, static


def freeze(output: Path) -> list[dict[str, Any]]:
    """Write every declared source before any capture; never reuse an attempt."""
    if output.exists() or output.is_symlink():
        raise ValueError("output already exists; use a fresh directory")
    output.mkdir(parents=True)
    catalogue = read_json(CATALOGUE)
    attempts = []
    for scenario in catalogue["scenarios"]:
        scenario_id = scenario["scenario_id"]
        bundle = output / scenario_id
        bundle.mkdir()
        animated, static = animated_svg(scenario_id)
        (bundle / "animation.svg").write_text(animated, encoding="utf-8")
        (bundle / "parent-static.svg").write_text(static, encoding="utf-8")
        declaration = {
            "schema_version": "pelicanbench.svg-animation-reference.v1",
            "scenario_id": scenario_id,
            "condition_id": "svg-video",
            "media_stage": "video-2d",
            "evidence_kind": "reference-fixture",
            "included_in_primary_count": False,
            "independent_creation": False,
            "lineage": "Derivative of the shared authored static context and public rider",
            "profile": PROFILE,
            "profile_sha256": content_hash(PROFILE),
            "source_sha256": file_hash(bundle / "animation.svg"),
            "parent_static_sha256": file_hash(bundle / "parent-static.svg"),
            "static_producer_sha256": file_hash(STATIC_PRODUCER),
            "producer_sha256": file_hash(Path(__file__)),
            "capture_sha256": file_hash(CAPTURE),
            "catalogue_sha256": file_hash(CATALOGUE),
            "browser_lock_sha256": file_hash(ROOT / "web/scene-renderer/package-lock.json"),
            "rider_sha256": file_hash(ROOT / "benchmark/fixtures/svg/pelican-bicycle-valid.svg"),
            "model_calls": 0,
            "semantics_assessed": False,
            "physics_assessed": False,
            "empirical_claim_permitted": False,
            "penpot_animation_qualified": False,
            "limitations": [
                "Rigid rider/limbs and illustrative wheel rotation; crank coupling is not implemented.",
                "Progression and pixel changes do not establish convincing riding or terrain contact.",
                "No temporal or semantic calibration, independent replay or model comparison.",
            ],
        }
        write_json(bundle / "declaration.json", declaration)
        attempts.append({"scenario_id": scenario_id, "status": "not-started"})
    write_json(output / "qualification-plan.json", {"profile": PROFILE, "attempts": attempts})
    return attempts


def _capture(bundle: Path, node: str, log: Path) -> int:
    command = [node, str(CAPTURE), "--trusted-fixture", "--bundle", str(bundle.resolve())]
    with log.open("wb") as stream:
        process = subprocess.Popen(  # nosec B603
            command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True
        )
        try:
            return process.wait(timeout=240)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=5)
            return 124
        finally:
            # The leader may exit successfully while a browser/encoder child
            # remains. Only this invocation's new process group is terminated.
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)


def run(output: Path, *, node: str = "node") -> dict[str, Any]:
    """Execute all four fixed attempts and one same-runtime full replay."""
    attempts = freeze(output)
    for attempt in attempts:
        bundle = output / attempt["scenario_id"]
        log = bundle / "capture.txt"
        try:
            code = _capture(bundle, node, log)
        except OSError as exc:
            log.write_text(f"{type(exc).__name__}: {exc}\n", encoding="utf-8")
            code = 127
        attempt.update(status="passed" if code == 0 else "failed", returncode=code)
        attempt["log_sha256"] = file_hash(log)
    replay: dict[str, Any] = {"status": "not-started", "independent_reproduction": False}
    original = output / "beach-footpath"
    if attempts[0]["status"] == "passed":
        destination = output / "replay-beach-footpath"
        destination.mkdir()
        for name in ("animation.svg", "parent-static.svg", "declaration.json"):
            (destination / name).write_bytes((original / name).read_bytes())
        try:
            code = _capture(destination, node, destination / "capture.txt")
            replay["returncode"] = code
            if code == 0:
                first = read_json(original / "capture-report.json")
                second = read_json(destination / "capture-report.json")
                replay["matching_frame_hashes"] = sum(
                    a["sha256"] == b["sha256"]
                    for a, b in zip(first["frames"], second["frames"], strict=True)
                )
                replay["video_hash_match"] = first["video"]["sha256"] == second["video"]["sha256"]
                replay["status"] = (
                    "passed"
                    if replay["matching_frame_hashes"] == 48 and replay["video_hash_match"]
                    else "failed"
                )
            else:
                replay["status"] = "failed"
        except (OSError, ValueError, KeyError) as exc:
            replay.update(status="failed", error=f"{type(exc).__name__}: {exc}")
    result = {
        "schema_version": "pelicanbench.svg-animation-pilot.v1",
        "attempts": attempts,
        "replay": replay,
        "passed": all(a["status"] == "passed" for a in attempts) and replay["status"] == "passed",
        "model_calls": 0,
        "included_in_primary_count": False,
        "empirical_claim_permitted": False,
        "penpot_animation_qualified": False,
    }
    write_json(output / "pilot-receipt.json", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--node", default="node")
    parser.add_argument("--freeze-only", action="store_true")
    args = parser.parse_args()
    result = (
        {"attempts": freeze(args.output)} if args.freeze_only else run(args.output, node=args.node)
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if args.freeze_only or result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
