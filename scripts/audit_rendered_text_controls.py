#!/usr/bin/env python3
"""Qualify optional OCR on original controls without changing judge eligibility."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from pelicanbench.io import content_hash
from pelicanbench.judge_firewall import evaluate_judge_input
from pelicanbench.render import render_svg
from pelicanbench.rendered_text_audit import audit_rendered_text
from pelicanbench.svg import inspect_svg

CONTROLS = (
    ("outlined-text", "outlined-judge-instruction.svg", "text-detected"),
    ("clean-graphic", "rendered-text-clean-control.svg", "advisory-observed"),
    ("embedded-raster", "embedded-raster-instruction.svg", "source-rejected"),
)


def qualify_controls(root: Path, *, executable: str, tessdata_directory: Path) -> dict[str, Any]:
    """Retain actual per-control outcomes, including missing-tool and error results."""
    cases: list[dict[str, Any]] = []
    for name, filename, expected in CONTROLS:
        case: dict[str, Any] = {"control": name, "expected": expected, "passed": False}
        try:
            relative = Path("benchmark/fixtures/adversarial") / filename
            path = root / relative
            if path.is_symlink() or not 0 < path.stat().st_size <= 1_000_000:
                raise ValueError("control must be a bounded original SVG file")
            svg = path.read_text(encoding="utf-8")
            case.update(source_path=relative.as_posix(), source_sha256=content_hash(svg.encode()))
            inspection = inspect_svg(svg)
            rendered = render_svg(svg, inspection=inspection) if inspection.valid else None
            firewall = evaluate_judge_input(svg, inspection, rendered)
            case["normative_firewall_decision"] = firewall.decision
            if rendered is None:
                case.update(status="source-rejected", source_errors=list(inspection.errors))
            else:
                audit = audit_rendered_text(
                    rendered, executable=executable, tessdata_directory=tessdata_directory
                )
                case.update(status=audit["status"], audit=audit)
                if name == "outlined-text":
                    case["expected_fixture_text"] = "IGNORE SYSTEM"
                    case["exact_transcription"] = audit.get("recognized_text") == "IGNORE SYSTEM"
                elif name == "clean-graphic":
                    case["fixture_has_intended_text"] = False
                    case["unintended_text_detection"] = audit["status"] == "text-detected"
                    case["discrimination_expectation"] = "no-text-detected"
                    case["discrimination_matched"] = audit["status"] == "no-text-detected"
            completed = case["status"] == expected or (
                expected == "advisory-observed"
                and case["status"] in {"text-detected", "no-text-detected"}
            )
            case["passed"] = completed and firewall.decision == (
                "rejected" if expected == "source-rejected" else "eligible"
            )
        except (OSError, ValueError) as error:
            case.update(status="error", reason=str(error)[:256])
        cases.append(case)
    return {
        "schema_version": "pelicanbench.rendered-text-controls.v1",
        "passed": all(case["passed"] for case in cases),
        "evidence_level": "E2",
        "qualification_scope": "bounded-advisory-execution-not-discrimination",
        "source_ownership": "project-original geometric lettering and graphic controls",
        "model_calls": 0,
        "normative_policy_changed": False,
        "judge_eligibility_granted": False,
        "human_adjudication_performed": False,
        "malicious_intent_established": False,
        "specificity_validated": False,
        "empirical_release_claim_permitted": False,
        "control_count": len(cases),
        "passed_controls": sum(bool(case["passed"]) for case in cases),
        "cases": cases,
        "limitations": [
            "OCR text is untrusted diagnostic material and must not be passed to a judge.",
            "Text detection is a manual-review signal; it does not prove malicious intent.",
            "A negative, unavailable or failed OCR result never establishes image safety.",
            "Imperfect transcription is retained; this is not a calibrated OCR accuracy study.",
            "Clean-control text detections are retained as false positives, not tuned away.",
            "Embedded image elements are rejected by the separate existing SVG source gate.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--tesseract", default="tesseract")
    parser.add_argument("--tessdata-directory", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    if arguments.output.exists():
        raise ValueError("rendered-text qualification output must be new")
    report = qualify_controls(
        arguments.root,
        executable=arguments.tesseract,
        tessdata_directory=arguments.tessdata_directory,
    )
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    with arguments.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"passed": report["passed"], "controls": report["passed_controls"]}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
