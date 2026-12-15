"""The retrospective namespace review cannot widen its inputs or replace evidence."""

from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract


@pytest.fixture
def runner(root: Path):
    return runpy.run_path(str(root / "scripts/verify_svg_namespace_compatibility.py"))


@pytest.fixture
def project(root: Path, tmp_path: Path, runner, monkeypatch) -> Path:
    project = tmp_path / "public-project"
    plan = json.loads((root / runner["PLAN"]).read_text())
    for relative in [*plan["source_bindings"], *(item["path"] for item in plan["inputs"])]:
        destination = project / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((root / relative).read_bytes())
    plan_path = project / runner["PLAN"]
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(json.dumps(plan))
    # These tests exercise admission and receipt boundaries, without duplicating
    # the real public render already retained by the compatibility execution.
    monkeypatch.setitem(
        runner["verify"].__globals__,
        "compare",
        lambda source, identity, *, group: {
            "identity": identity,
            "group": group,
            "source_gate": {"accepted": True},
            "candidate_would_add_rejection": False,
        },
    )
    return project


@pytest.mark.parametrize("extra", ["absolute", "parent", "undeclared-source"])
def test_unknown_source_binding_is_rejected_before_read(
    project: Path, tmp_path: Path, runner, monkeypatch, extra: str
) -> None:
    plan_path = project / runner["PLAN"]
    plan = json.loads(plan_path.read_text())
    relative = {
        "absolute": str(tmp_path / "synthetic-private-marker.json"),
        "parent": "../synthetic-private-marker.json",
        "undeclared-source": "src/pelicanbench/not-declared.py",
    }[extra]
    forbidden = project / relative
    forbidden.parent.mkdir(parents=True, exist_ok=True)
    payload = b"synthetic review fixture; no actual private data"
    forbidden.write_bytes(payload)
    plan["source_bindings"] = {relative: runner["digest"](payload), **plan["source_bindings"]}
    plan_path.write_text(json.dumps(plan))
    read_bytes = Path.read_bytes

    def guarded_read(path: Path):
        assert path != forbidden, "undeclared source was read before its rejection"
        return read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", guarded_read)
    with pytest.raises(ValueError):
        runner["verify"](project)


def test_missing_normative_binding_cannot_claim_complete_integrity(project: Path, runner) -> None:
    path = project / runner["PLAN"]
    plan = json.loads(path.read_text())
    del plan["source_bindings"]["benchmark/protocol/v1-study-lock.json"]
    path.write_text(json.dumps(plan))
    with pytest.raises(ValueError):
        runner["verify"](project)


@pytest.mark.parametrize("kind", ["file", "directory", "plan"])
def test_source_and_plan_symlinks_are_rejected(
    project: Path, tmp_path: Path, runner, kind: str
) -> None:
    relative = {
        "file": "src/pelicanbench/svg.py",
        "directory": "src/pelicanbench",
        "plan": runner["PLAN"],
    }[kind]
    path = project / relative
    external = tmp_path / f"symlink-target-{kind}"
    path.rename(external)
    path.symlink_to(external, target_is_directory=kind == "directory")
    with pytest.raises(ValueError):
        runner["verify"](project)


def _reject_verify(monkeypatch, runner) -> None:
    def forbidden_verify(root):
        raise AssertionError("output rejection must precede reading the comparison inputs")

    monkeypatch.setitem(runner["main"].__globals__, "verify", forbidden_verify)


def test_existing_receipt_is_rejected_before_comparison(project: Path, runner, monkeypatch) -> None:
    output = project / "benchmark/evidence/prior-receipt.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("prior immutable fixture receipt")
    _reject_verify(monkeypatch, runner)
    monkeypatch.setattr(sys, "argv", ["review", "--root", str(project), "--output", str(output)])
    with pytest.raises((FileExistsError, ValueError)):
        runner["main"]()
    assert output.read_text() == "prior immutable fixture receipt"


@pytest.mark.parametrize(
    "relative",
    [
        "src/pelicanbench/new-output.json",
        "benchmark/fixtures/svg/new-output.json",
        "../outside-output.json",
        "benchmark/evidence/report.txt",
    ],
)
def test_output_is_only_json_beneath_declared_evidence_directories(
    project: Path, runner, monkeypatch, relative: str
) -> None:
    output = project / relative
    _reject_verify(monkeypatch, runner)
    monkeypatch.setattr(sys, "argv", ["review", "--root", str(project), "--output", str(output)])
    with pytest.raises(ValueError):
        runner["main"]()
    assert not output.exists()


def test_output_symlink_ancestor_is_rejected_before_comparison(
    project: Path, runner, monkeypatch
) -> None:
    (project / "artifacts").mkdir()
    target = project / "benchmark/evidence"
    target.mkdir(parents=True, exist_ok=True)
    (project / "artifacts/linked").symlink_to(target, target_is_directory=True)
    output = project / "artifacts/linked/new.json"
    _reject_verify(monkeypatch, runner)
    monkeypatch.setattr(sys, "argv", ["review", "--root", str(project), "--output", str(output)])
    with pytest.raises(ValueError):
        runner["main"]()
    assert not (target / "new.json").exists()


@pytest.mark.parametrize("directory", ["artifacts", "benchmark/evidence"])
def test_fresh_evidence_output_is_accepted(project: Path, runner, monkeypatch, directory) -> None:
    output = project / directory / "new.json"
    report = {"counts": {}, "fixture": True}
    monkeypatch.setitem(runner["main"].__globals__, "verify", lambda root: report)
    monkeypatch.setattr(sys, "argv", ["review", "--root", str(project), "--output", str(output)])
    assert runner["main"]() == 0
    assert json.loads(output.read_text()) == report
