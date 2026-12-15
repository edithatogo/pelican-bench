"""The optional practice UI must reject an unsafe runtime before UI imports."""

from __future__ import annotations

import runpy
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_practice_runtime_guard_runs_before_gradio_import(monkeypatch):
    guard = types.ModuleType("pelicanbench.optional_runtime")
    attempted = []

    def reject_runtime():
        attempted.append("guard")
        raise RuntimeError("runtime rejected before importing the UI")

    guard.verify_json_runtime = reject_runtime
    monkeypatch.setitem(sys.modules, "pelicanbench.optional_runtime", guard)
    # A sentinel makes this check effective even if Gradio is installed locally.

    class RejectGradioImport:
        def find_spec(self, fullname, path=None, target=None):
            if fullname == "gradio":
                attempted.append("gradio")
                raise AssertionError("Gradio imported before the runtime was accepted")
            return None

    monkeypatch.delitem(sys.modules, "gradio", raising=False)
    monkeypatch.setattr(sys, "meta_path", [RejectGradioImport(), *sys.meta_path])
    with pytest.raises(RuntimeError, match="runtime rejected before importing the UI"):
        runpy.run_path(str(ROOT / "hf/human-calibration/reference_v2.py"))
    assert attempted == ["guard"]
