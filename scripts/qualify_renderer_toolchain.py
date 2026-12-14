#!/usr/bin/env python3
"""Record current engineering conformance without replacing the historical T14 freeze."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
from dataclasses import asdict
from pathlib import Path

import cairocffi

from pelicanbench.io import write_json
from pelicanbench.render import render_svg
from pelicanbench.render_bridge import compare_renderers
from pelicanbench.timeutil import utc_now_iso

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = "benchmark/toolchains/renderer-reference-main-2e215c6.json"
OUTPUT = "benchmark/toolchains/renderer-current.json"
INPUTS = ("src/pelicanbench/render.py", "pyproject.toml", "uv.lock")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def qualify(root: Path) -> dict[str, object]:
    reference = json.loads((root / REFERENCE).read_text())
    cases = []
    for expected in reference["cases"]:
        source = root / expected["path"]
        actual = render_svg(source.read_text(encoding="utf-8"))
        cases.append(
            {
                **expected,
                "observed_render_hash": actual.render_hash,
                "passed": digest(source) == expected["source_sha256"]
                and actual.render_hash == expected["render_hash"],
            }
        )
    bridge = compare_renderers((root / reference["cases"][0]["path"]).read_text())
    bridge_data = {**asdict(bridge), "materially_different": bridge.materially_different}
    passed = all(case["passed"] for case in cases) and not bridge.materially_different
    return {
        "schema_version": "1.0.0",
        "status": "public-fixture-conformance" if passed else "conformance-failed",
        "evidence_level": "E2",
        "observed_at": utc_now_iso(),
        "reference_commit": reference["repository_commit"],
        "reference_sha256": digest(root / REFERENCE),
        "inputs": {relative: digest(root / relative) for relative in INPUTS},
        "runtime": {
            "python": platform.python_version(),
            "cairo": cairocffi.cairo_version_string(),
            **{name: importlib.metadata.version(name) for name in ("CairoSVG", "Pillow", "numpy")},
        },
        "cases": cases,
        "renderer_bridge": bridge_data,
        "passed": passed,
        "authority_effect": {
            "historical_freeze": False,
            "human_ratings": False,
            "empirical_promotion": False,
            "publication": False,
            "independent_reproduction": False,
        },
        "limitation": "Two public fixture comparisons and renderer bridge; no T14 or empirical promotion.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, default=Path(OUTPUT))
    args = parser.parse_args()
    report = qualify(args.root)
    output = args.output if args.output.is_absolute() else args.root / args.output
    write_json(output, report)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
