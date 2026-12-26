"""Checkout bindings for the T09 receiving tests."""

import os
from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def t09_runtime_root(root: Path, pytestconfig: pytest.Config) -> Path:
    """Keep evidence at the canonical root and bind imports to the test runner's tree."""
    if "MUTANT_UNDER_TEST" not in os.environ:
        return root

    # run_mutation_campaign.py selects the canonical tests but instruments
    # mutants/src. Never infer the expected checkout from an imported module.
    staged = root / "mutants"
    assert Path.cwd() == staged
    assert pytestconfig.getini("pythonpath") == [staged / "src"]
    for relative in (
        "scripts/diagnose_t09_coverage.py",
        "scripts/qualify_t09_analysis.py",
        "scripts/t09_evaluator_design.py",
        "uv.lock",
    ):
        assert (staged / relative).read_bytes() == (root / relative).read_bytes()
    return staged
