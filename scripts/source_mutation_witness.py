"""Pytest call-phase evidence for an isolated supplementary source mutation."""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

_CALLS: list[dict] = []
_COUNTS: dict[str, int] = {}
_COLLECTED: list[str] = []
_COLLECTION_ERRORS: list[str] = []
_NON_CALL_FAILURES: list[dict] = []


def pytest_collection_finish(session) -> None:
    _COLLECTED.extend(item.nodeid for item in session.items)


def pytest_collectreport(report) -> None:
    if report.failed:
        _COLLECTION_ERRORS.append(report.nodeid)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    """Count the real method body during the test, excluding setup and imports."""
    target = os.environ["PB_SOURCE_MUTATION_TARGET"]
    qualified_name = os.environ["PB_SOURCE_MUTATION_QUALNAME"]
    count = 0

    def profile(frame, event, arg):
        nonlocal count
        if (
            event == "call"
            and frame.f_code.co_filename == target
            and frame.f_code.co_qualname == qualified_name
        ):
            count += 1

    previous = sys.getprofile()
    sys.setprofile(profile)
    try:
        yield
    finally:
        sys.setprofile(previous)
        _COUNTS[item.nodeid] = count


def pytest_runtest_logreport(report) -> None:
    if report.when == "call":
        _CALLS.append(
            {
                "nodeid": report.nodeid,
                "outcome": report.outcome,
                "target_calls": _COUNTS.get(report.nodeid, 0),
            }
        )
    elif report.failed:
        _NON_CALL_FAILURES.append({"nodeid": report.nodeid, "phase": report.when})


def pytest_sessionfinish(session, exitstatus) -> None:
    target = Path(os.environ["PB_SOURCE_MUTATION_TARGET"])
    module = sys.modules.get(os.environ["PB_SOURCE_MUTATION_MODULE"])
    imported = getattr(module, "__file__", None)
    target_hash = hashlib.sha256(target.read_bytes()).hexdigest() if target.is_file() else None
    evidence = {
        "schema_version": "1.0.0",
        "pytest_exitstatus": int(exitstatus),
        "selected_tests": _COLLECTED,
        "calls": _CALLS,
        "non_call_failures": _NON_CALL_FAILURES,
        "collection_errors": _COLLECTION_ERRORS,
        "imported_path": imported,
        "expected_path": str(target),
        "import_verified": bool(imported and Path(imported).resolve() == target),
        "target_sha256": target_hash,
        "target_sha256_verified": target_hash == os.environ["PB_SOURCE_MUTATION_SHA256"],
    }
    Path(os.environ["PB_SOURCE_MUTATION_WITNESS"]).write_text(
        json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
