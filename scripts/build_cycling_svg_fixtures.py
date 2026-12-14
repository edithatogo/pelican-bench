#!/usr/bin/env python3
"""Build public cycling-context SVG fixtures with the existing trusted rider.

These are hand-authored engineering fixtures, not sampled model outputs or
semantic ground truth. The heritage source and its scoring protocol are unchanged.
"""

from __future__ import annotations

import argparse
import json
import platform
from pathlib import Path

import cairosvg

from pelicanbench.io import file_hash, write_json
from pelicanbench.svg import assert_safe_svg

ROOT = Path(__file__).resolve().parents[1]
RIDER = ROOT / "benchmark/fixtures/svg/pelican-bicycle-valid.svg"
SCENARIOS = (
    "beach-footpath",
    "velodrome",
    "enduro-world-championships",
    "belgian-cobbled-classic",
)


def context_svg(scenario: str) -> str:
    """Return a fixed, self-contained scene; labels are diagnostic only."""
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown cycling scenario: {scenario}")
    rider = RIDER.read_text(encoding="utf-8").split(">", 1)[1].rsplit("</svg>", 1)[0]
    sky = '<rect width="800" height="800" fill="#dcecf2"/>'
    extra = ""
    y = 190
    if scenario == "beach-footpath":
        background = (
            sky
            + '<circle cx="690" cy="95" r="42" fill="#f4d774"/>'
            + '<path d="M0 305 Q200 290 400 305 T800 305 V460 H0Z" fill="#5ca7bb"/>'
            + '<path d="M0 370 Q100 350 200 370 T400 370 T600 370 T800 370" '
            'fill="none" stroke="#e9f7f4" stroke-width="8"/>'
            + '<path d="M0 440 Q230 400 460 445 T800 430 V550 H0Z" fill="#dfce9e"/>'
            + '<path d="M0 520 Q300 495 800 510 V735 H0Z" fill="#bac3c4"/>'
            + '<path d="M0 520 Q300 495 800 510 M0 735H800" '
            'fill="none" stroke="#f7f4ea" stroke-width="12"/>'
            + '<path d="M0 743H800V800H0Z" fill="#799365"/>'
        )
        for x in (35, 95, 700, 760):
            background += (
                f'<path d="M{x} 515V446 M{x} 447H{x + 40}" stroke="#796d58" stroke-width="8"/>'
            )
    elif scenario == "velodrome":
        y = 270
        background = (
            '<rect width="800" height="800" fill="#e7ebee"/>'
            '<path d="M0 170H800V310H0Z" fill="#687a8e"/>'
            '<path d="M0 195H800 M0 230H800 M0 265H800" stroke="#aab6c2" stroke-width="10"/>'
            '<ellipse cx="400" cy="535" rx="485" ry="250" fill="#c69c65"/>'
        )
        for n in range(7):
            background += (
                f'<ellipse cx="400" cy="{535 - n * 6}" rx="{475 - n * 17}" ry="{240 - n * 15}" '
                'fill="none" stroke="#b48a58" stroke-width="2"/>'
            )
        background += (
            '<ellipse cx="400" cy="512" rx="415" ry="190" fill="none" stroke="#c84747" stroke-width="5"/>'
            '<ellipse cx="400" cy="502" rx="385" ry="160" fill="none" stroke="#3f7fa1" stroke-width="7"/>'
            '<ellipse cx="400" cy="485" rx="340" ry="120" fill="#759c91"/>'
            '<ellipse cx="400" cy="485" rx="340" ry="120" fill="none" stroke="#e7e9df" stroke-width="9"/>'
        )
    elif scenario == "enduro-world-championships":
        background = sky + (
            '<path d="M0 290L150 140L270 250L420 90L610 230L800 150V800H0Z" fill="#7e9b8d"/>'
            '<path d="M0 400Q300 370 800 660V800H0Z" fill="#617f55"/>'
            '<path d="M0 490Q370 510 800 700L800 800Q390 665 0 675Z" fill="#aa8057"/>'
        )
        for x, h in ((35, 180), (130, 150), (660, 190), (750, 220)):
            background += (
                f'<path d="M{x} {430 - h}V490" stroke="#705b42" stroke-width="14"/>'
                f'<path d="M{x} {360 - h}L{x - 65} {450 - h}H{x + 65}Z" fill="#365e4d"/>'
                f'<path d="M{x} {410 - h}L{x - 75} {520 - h}H{x + 75}Z" fill="#416b50"/>'
            )
        background += (
            '<path d="M20 465L775 630 M20 700L775 795" stroke="#f5ece1" stroke-width="8"/>'
            '<path d="M20 465L775 630 M20 700L775 795" stroke="#bc5148" stroke-width="8" stroke-dasharray="35 35"/>'
        )
        for x, ry in ((55, 580), (350, 667), (650, 720), (730, 680)):
            background += f'<path d="M{x - 24} {ry}L{x - 10} {ry - 20}L{x + 20} {ry - 16}L{x + 30} {ry}Z" fill="#777d76"/>'
        # A visible fork and tyre width distinguish the MTB fixture from a road bike.
        extra = (
            '<circle cx="180" cy="350" r="70" fill="none" stroke="#263238" stroke-width="16"/>'
            '<circle cx="430" cy="350" r="70" fill="none" stroke="#263238" stroke-width="16"/>'
            '<path d="M392 220L430 350 M384 225L418 345" stroke="#526978" stroke-width="6"/>'
            '<path d="M260 258L282 270L264 282L288 293L278 305" fill="none" stroke="#758896" stroke-width="5"/>'
        )
    else:
        background = (
            '<rect width="800" height="800" fill="#c9d1d4"/>'
            '<path d="M0 320Q150 270 320 340T800 300V600H0Z" fill="#7e956d"/>'
        )
        for x, w, h in ((35, 110, 155), (165, 125, 190), (630, 125, 165)):
            background += (
                f'<rect x="{x}" y="{390 - h}" width="{w}" height="{h}" fill="#a77860"/>'
                f'<path d="M{x - 10} {390 - h}L{x + w / 2} {330 - h}L{x + w + 10} {390 - h}Z" fill="#5f646b"/>'
                f'<rect x="{x + 18}" y="{415 - h}" width="24" height="35" fill="#d9e0dd"/>'
                f'<rect x="{x + w - 42}" y="{415 - h}" width="24" height="35" fill="#d9e0dd"/>'
            )
        background += '<path d="M0 500Q400 475 800 510V800H0Z" fill="#787e80"/>'
        for row in range(10):
            for col in range(18):
                x = col * 48 - (row % 2) * 24
                background += (
                    f'<rect x="{x}" y="{512 + row * 29}" width="43" height="23" rx="5" '
                    f'fill="{("#989d9b", "#89918f", "#a0a39c")[(row + col) % 3]}"/>'
                )
        background += (
            '<path d="M15 500V365H145V500 M655 500V365H785V500" fill="none" stroke="#d7ddda" stroke-width="8"/>'
            '<path d="M48 360V235" stroke="#6b706c" stroke-width="5"/>'
            '<path d="M50 240H75V295H50Z" fill="#242a2c"/>'
            '<path d="M75 240H100V295H75Z" fill="#e5c54c"/>'
            '<path d="M100 240H125V295H100Z" fill="#bc4341"/>'
        )
    # Rendered context and riding relations require human assessment; IDs cannot award points.
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="800" viewBox="0 0 800 800">'
        f"<title>Pelican cycling reference: {scenario}</title>"
        f'<g id="setting">{background}</g>'
        f'<g id="rider" transform="translate(90 {y})">{rider}{extra}'
        '<circle cx="370" cy="82" r="5" fill="#20242a"/></g></svg>\n'
    )


def build(output: Path) -> None:
    """Create fresh bundles, preserving all prior attempts."""
    if output.exists() or output.is_symlink():
        raise ValueError("output already exists; use a fresh directory")
    output.mkdir(parents=True)
    for scenario in SCENARIOS:
        bundle = output / scenario
        bundle.mkdir()
        svg = context_svg(scenario)
        inspection = assert_safe_svg(svg)
        source = bundle / "scene.svg"
        source.write_text(svg, encoding="utf-8")
        cairosvg.svg2png(
            bytestring=svg.encode(),
            write_to=str(bundle / "preview.png"),
            output_width=512,
            output_height=512,
        )
        write_json(
            bundle / "fixture-metadata.json",
            {
                "schema_version": "0.1.0",
                "experiment_id": "pelican-cycling-context/0.1",
                "scenario_id": scenario,
                "condition_id": "svg-code",
                "media_stage": "static-2d",
                "evidence_kind": "reference-fixture",
                "runtime": {
                    "application": "SVG/CairoSVG",
                    "application_version": str(cairosvg.__version__),
                    "python_version": platform.python_version(),
                    "control_method": "trusted-reference-code",
                    "capture_method": "CairoSVG fixed 512x512",
                    "producer_source_sha256": file_hash(Path(__file__)),
                    "rider_source_sha256": file_hash(RIDER),
                },
                "source_sha256": file_hash(source),
                "canonical_svg_hash": inspection.canonical_hash,
                "semantic_assessment": "not-performed",
                "application_qualified": False,
                "empirical_claim_permitted": False,
            },
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        build(args.output)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps({"bundles": len(SCENARIOS), "output": str(args.output)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
