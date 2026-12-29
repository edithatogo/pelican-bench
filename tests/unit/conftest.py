"""Checkout bindings for the T09 receiving tests."""

import os
from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def t09_runtime_root(root: Path, import_checkout: Path) -> Path:
    """Keep evidence at the canonical root and bind imports to the test runner's tree."""
    # Respect the runner's configured import path even during setup, when
    # MUTANT_UNDER_TEST may be absent. A marked worker must use the staged tree.
    staged = root / "mutants"
    if "MUTANT_UNDER_TEST" in os.environ:
        assert Path.cwd() == staged
        assert import_checkout == staged
    if import_checkout == root:
        return root

    assert import_checkout == staged
    for relative in (
        "scripts/diagnose_t09_coverage.py",
        "scripts/qualify_t09_analysis.py",
        "scripts/t09_evaluator_design.py",
        "uv.lock",
    ):
        assert (staged / relative).read_bytes() == (root / relative).read_bytes()
    return staged
