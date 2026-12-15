#!/usr/bin/env python3
"""Compare the advisory namespace proposal with unchanged public-input gates."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import cairocffi
import cairosvg

from pelicanbench.render import SVGRenderError, render_svg
from pelicanbench.svg import inspect_svg
from pelicanbench.svg_namespace_audit import audit_svg_namespaces

PLAN = "benchmark/qualification/t06-namespace-compatibility-plan.json"
PUBLIC_DIRS = (
    "benchmark/fixtures/svg",
    "benchmark/fixtures/adversarial",
    "data/candidates/licensed-history",
)
SOURCE_PATHS = frozenset(
    {
        "src/pelicanbench/svg.py",
        "src/pelicanbench/render.py",
        "src/pelicanbench/scoring.py",
        "src/pelicanbench/svg_namespace_audit.py",
        "benchmark/protocol/lock-spec.json",
        "benchmark/protocol/v1-study-lock.json",
    }
)
MAX_BYTES = 2_000_000


def digest(payload: bytes) -> str:
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def bounded_bytes(root: Path, path: str) -> bytes:
    relative = Path(path)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("namespace comparison requires a bounded repository path")
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("namespace compatibility inputs cannot use symlinks")
    if not current.is_file():
        raise ValueError("namespace comparison requires a regular file")
    with current.open("rb") as stream:
        payload = stream.read(MAX_BYTES + 1)
    if not payload or len(payload) > MAX_BYTES:
        raise ValueError("namespace compatibility input exceeds the bounded SVG profile")
    return payload


def public_bytes(root: Path, path: str) -> bytes:
    relative = Path(path)
    if relative.parent.as_posix() not in PUBLIC_DIRS or relative.suffix != ".svg":
        raise ValueError("namespace compatibility input is outside the declared public scope")
    return bounded_bytes(root, path)


def preflight_output(root: Path, output: Path) -> Path:
    target = output.absolute()
    try:
        relative = target.relative_to(root)
    except ValueError as exc:
        raise ValueError("namespace output must be repository evidence") from exc
    if (
        ".." in relative.parts
        or target.suffix != ".json"
        or not (
            relative.parts[:1] == ("artifacts",) or relative.parts[:2] == ("benchmark", "evidence")
        )
    ):
        raise ValueError("namespace output must be JSON beneath evidence or artifacts")
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("namespace output cannot use symlinks")
    if target.exists():
        raise FileExistsError("namespace output already exists; retain the prior receipt")
    return target


def compare(source: str, identity: str, *, group: str) -> dict[str, Any]:
    checked = inspect_svg(source)
    diagnostic = audit_svg_namespaces(source)
    rendered: dict[str, Any]
    if not checked.valid:
        rendered = {"status": "not-attempted-source-rejected", "error": None}
    else:
        try:
            actual = render_svg(source, size=512, inspection=checked)
            rendered = {"status": "rendered", **actual.diagnostics()}
        except SVGRenderError as exc:
            rendered = {"status": "render-failed", "error": str(exc)[:1000]}
    return {
        "identity": identity,
        "group": group,
        "source_sha256": digest(source.encode("utf-8")),
        "source_gate": {"accepted": checked.valid, "errors": list(checked.errors)},
        "canonical_render": rendered,
        "namespace_candidate": diagnostic,
        "candidate_would_add_rejection": checked.valid
        and not (diagnostic["complete"] and diagnostic["element_namespaces_match"] is True),
    }


def verify(root: Path) -> dict[str, Any]:
    plan_bytes = bounded_bytes(root, PLAN)
    plan = json.loads(plan_bytes)
    source_bindings = plan["source_bindings"]
    if not isinstance(source_bindings, dict) or set(source_bindings) != SOURCE_PATHS:
        raise ValueError("namespace plan must bind exactly the six approved source paths")
    inventory = sorted(
        path.relative_to(root).as_posix()
        for directory in PUBLIC_DIRS
        for path in (root / directory).glob("*.svg")
    )
    declared = [item["path"] for item in plan["inputs"]]
    if len(declared) != len(set(declared)) or sorted(declared) != inventory:
        raise ValueError("public namespace inventory differs from the recorded plan")
    for path, expected in source_bindings.items():
        if digest(bounded_bytes(root, path)) != expected:
            raise ValueError(f"namespace comparison source drift: {path}")
    rows: list[dict[str, Any]] = []
    for item in plan["inputs"]:
        payload = public_bytes(root, item["path"])
        if digest(payload) != item["sha256"]:
            raise ValueError(f"public namespace input drift: {item['path']}")
        rows.append(compare(payload.decode("utf-8"), item["path"], group="existing-public"))
    for name, source in plan["synthetic_boundary_cases"].items():
        rows.append(compare(source, name, group="synthetic-boundary"))
    for path, expected in source_bindings.items():
        if digest(bounded_bytes(root, path)) != expected:
            raise ValueError(f"comparison changed a bound source: {path}")
    for item in plan["inputs"]:
        if digest(public_bytes(root, item["path"])) != item["sha256"]:
            raise ValueError(f"comparison changed a public source: {item['path']}")
    return {
        "schema_version": "pelicanbench.namespace-compatibility-review.v1",
        "recorded_at": datetime.now(UTC).isoformat(),
        "evidence_level": "E2",
        "plan_sha256": digest(plan_bytes),
        "script_sha256": digest(Path(__file__).read_bytes()),
        "source_bindings": source_bindings,
        "runtime": {
            "python": platform.python_version(),
            "cairosvg": cairosvg.__version__,
            "cairo": cairocffi.cairo_version_string(),
        },
        "results": rows,
        "counts": {
            group: {
                "inputs": sum(row["group"] == group for row in rows),
                "source_accepted": sum(
                    row["group"] == group and row["source_gate"]["accepted"] for row in rows
                ),
                "candidate_additional_rejections": sum(
                    row["group"] == group and row["candidate_would_add_rejection"] for row in rows
                ),
            }
            for group in ("existing-public", "synthetic-boundary")
        },
        "original_canary_execution": plan["original_canary_execution"],
        "original_canary_observation": plan["original_canary_observation"],
        "original_canary_reexecuted": False,
        "contamination": {
            "proposal_follows_public_canary_observation": True,
            "compatibility_inputs_are_public_development_material": True,
            "prospective_or_held_out_validation": False,
            "sealed_or_human_inputs_accessed": False,
            "canary_outcomes_relabelled": False,
        },
        "normative_sources_and_public_inputs_unchanged": True,
        "normative_policy_changed": False,
        "scientific_acceptance_granted": False,
        "judge_eligibility_granted": False,
        "human_promotion_performed": False,
        "model_calls": 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    output = preflight_output(root, args.output)
    report = verify(root)
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    output.parent.mkdir(parents=True, exist_ok=True)
    preflight_output(root, output)
    with output.open("x", encoding="utf-8") as stream:
        stream.write(payload)
    print(json.dumps(report["counts"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
