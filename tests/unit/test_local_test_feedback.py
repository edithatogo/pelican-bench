from __future__ import annotations

import json
import os
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def feedback(root: Path):
    return runpy.run_path(str(root / "scripts/local_test_feedback.py"))


def test_only_python_bodies_can_reuse_the_local_dependency_map(feedback):
    inputs = {
        "src/example.py": "old-code",
        "tests/test_example.py": "old-test",
        "tests/conftest.py": "fixture-definition",
        "benchmark/fixture.svg": "fixture-bytes",
        "uv.lock": "locked-dependencies",
        "scripts/local_test_feedback.py": "profile",
    }
    context = {"revision": "one", "tags": "tags", "packages": {"pytest": "9"}}
    binding = feedback["cache_binding"]
    original = binding(inputs, context)
    assert binding(inputs | {"src/example.py": "new-code"}, context) == original
    assert binding(inputs | {"tests/test_example.py": "new-test"}, context) == original
    for name in ("tests/conftest.py", "benchmark/fixture.svg", "uv.lock"):
        assert binding(inputs | {name: "changed"}, context) != original
    assert binding(inputs | {"tests/test_new.py": "new-test"}, context) != original
    assert binding(inputs | {"src/example.py": "missing-or-gitlink"}, context) != original
    assert binding(inputs, context | {"revision": "two"}) != original
    assert binding(inputs, context | {"tags": "new-tag"}) != original
    assert binding(inputs, context | {"packages": {"pytest": "10"}}) != original


def test_environment_binding_excludes_executor_noise_but_keeps_profile_inputs(feedback):
    select = feedback["environment_inputs"]
    initial = {"LANG": "C.UTF-8", "PYTHONPATH": "src", "PB_EXPECTED_CAIRO_VERSION": "1.18"}
    assert select(initial | {"EXECUTOR_SESSION_ID": "one"}) == initial
    assert select(initial | {"EXECUTOR_SESSION_ID": "two"}) == initial
    assert select(initial | {"LD_LIBRARY_PATH": "/new/native/libs"}) != initial


def test_cache_requires_success_receipt_matching_database_bytes(feedback, tmp_path):
    database = tmp_path / "database"
    database.write_bytes(b"recorded dependencies")
    state = tmp_path / "state.json"
    assert not feedback["cache_matches"](state, database, "binding")
    state.write_text(
        json.dumps({"binding": "binding", "database": feedback["digest"](database.read_bytes())})
    )
    assert feedback["cache_matches"](state, database, "binding")
    assert not feedback["cache_matches"](state, database, "different")
    database.write_bytes(b"corrupted")
    assert not feedback["cache_matches"](state, database, "binding")
    state.write_text("interrupted {")
    assert not feedback["cache_matches"](state, database, "binding")


def test_no_change_and_setup_failure_are_not_profile_passes(feedback):
    report = feedback["Counts"]()
    assert report.outcome(0, "select") == "no-changed-tests"
    assert report.outcome(0, "baseline") == "failed"
    report.pytest_itemcollected(SimpleNamespace(nodeid="test_one"))
    report.pytest_runtest_logreport(
        SimpleNamespace(nodeid="test_one", when="setup", outcome="failed")
    )
    assert report.outcome(1, "select") == "failed"
    assert report.executed == []
    assert report.outcomes == {"setup:failed": 1}
    report.pytest_runtest_logreport(
        SimpleNamespace(nodeid="test_two", when="call", outcome="passed")
    )
    assert report.executed == [
        {"nodeid_excerpt": "test_two", "nodeid_sha256": feedback["digest"](b"test_two")}
    ]
    assert report.outcome(0, "select") == "failed"  # Preserve reported failure even with rc0.


@pytest.mark.parametrize("failure", ["test-failed", "aborted", "receipt-error"])
def test_failed_baseline_invalidates_prior_learning(feedback, tmp_path, monkeypatch, failure):
    main = feedback["main"]
    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(main.__globals__, "__file__", str(tmp_path / "scripts/profile.py"))
    monkeypatch.setitem(main.__globals__, "snapshot", lambda _: {"example.py": "source"})
    monkeypatch.setitem(main.__globals__, "git", lambda *_: "fixed-revision")
    monkeypatch.setattr(sys, "gettrace", lambda: None)
    monkeypatch.setattr(feedback["importlib"].metadata, "version", lambda _: "2.4.2")
    cache = tmp_path / ".pytest_cache/pelican-feedback"
    requested = iter(["passed", failure, "passed"])

    def fake_pytest(_args, *, plugins):
        outcome = next(requested)
        if outcome == "aborted":
            raise RuntimeError("interrupted baseline")
        plugins[0].pytest_runtest_logreport(
            SimpleNamespace(
                nodeid="example",
                when="call",
                outcome="failed" if outcome == "test-failed" else "passed",
            )
        )
        (cache / ".testmondata").write_bytes(b"learned dependency map")
        return 1 if outcome == "test-failed" else 0

    monkeypatch.setattr(pytest, "main", fake_pytest)
    # Restore environment that the command owns, including its direct writes.
    monkeypatch.setenv("TESTMON_DATAFILE", "")
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "")
    original_open = Path.open

    def open_receipt(path, *args, **kwargs):
        if failure == "receipt-error" and path == tmp_path / "receipt-1.json":
            raise OSError("receipt could not be retained")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", open_receipt)
    for index, mode in enumerate(("rebuild", "baseline", "select")):
        for key in list(os.environ):
            if key.startswith(("COVERAGE_", "TESTMON_", "TMNET_")) or key in {
                "PYTEST_ADDOPTS",
                "PYTEST_PLUGINS",
            }:
                monkeypatch.delenv(key)
        output = tmp_path / f"receipt-{index}.json"
        monkeypatch.setattr(sys, "argv", ["profile.py", "--mode", mode, "--output", str(output)])
        if index == 1 and failure == "aborted":
            with pytest.raises(RuntimeError, match="interrupted baseline"):
                main()
        elif index == 1 and failure == "receipt-error":
            with pytest.raises(OSError, match="receipt could not be retained"):
                main()
        else:
            assert main() == (1 if index == 1 else 0)
        if index == 1:
            assert not (cache / "state.json").exists()
        if index == 2:
            assert json.loads(output.read_text())["actual_mode"] == "rebuild"
