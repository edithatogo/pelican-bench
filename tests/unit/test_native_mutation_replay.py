"""Native exits need generated-body failure evidence before qualification."""

from __future__ import annotations

import importlib.util
import json
import marshal
import os
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def replay(root: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.syspath_prepend(str(root / "scripts"))
    return runpy.run_path(str(root / "scripts/replay_native_mutants.py"))


@pytest.mark.parametrize(
    "names,repetitions,budget",
    [
        ([], 1, 10),
        (["example.*"], 1, 10),
        (["example.x_value__mutmut_1"] * 2, 1, 10),
        (["example.x_value__mutmut_1"], 0, 10),
        (["example.x_value__mutmut_1"], 4, 10),
        (["example.x_value__mutmut_1"], 1, 0),
        (["example.x_value__mutmut_1"], 1, 901),
        (["example.x_value__mutmut_1"], 1, float("nan")),
        (["example.x_value__mutmut_1"], 1, float("inf")),
    ],
)
def test_replay_requires_exact_unique_mutants_and_finite_limits(replay, names, repetitions, budget):
    with pytest.raises(ValueError):
        replay["validate_request"](names, repetitions=repetitions, budget_seconds=budget)


def test_valid_request_cannot_expand_to_the_whole_native_campaign(replay):
    assert replay["validate_request"](
        ["example.x_value__mutmut_1"], repetitions=2, budget_seconds=60
    ) == ("example.x_value__mutmut_1",)
    with pytest.raises(ValueError):
        replay["validate_request"](
            [f"example.x_value__mutmut_{number}" for number in range(1, 10)],
            repetitions=1,
            budget_seconds=60,
        )


@pytest.mark.parametrize("body", ["number + 1", "number[1:3]"])
def test_generated_identity_survives_serialization_but_detects_changed_code(
    root: Path, body: str
) -> None:
    witness = runpy.run_path(str(root / "scripts/native_mutation_witness.py"))
    fingerprint = witness["code_fingerprint"]
    original = compile(f"def value(number):\n    return {body}\n", "generated.py", "exec")
    reloaded = marshal.loads(marshal.dumps(original))
    assert original is not reloaded
    assert fingerprint(original) == fingerprint(reloaded)
    changed = compile("def value(number):\n    return None\n", "generated.py", "exec")
    assert fingerprint(original) != fingerprint(changed)


def _git(project: Path, *arguments: str) -> None:
    subprocess.run(
        ["git", "-c", "core.fsmonitor=false", *arguments],
        cwd=project,
        capture_output=True,
        check=True,
        timeout=30,
    )


def _project(root: Path, parent: Path, *, noop: bool, cleanup_error: bool) -> Path:
    project = parent / "project"
    project.mkdir()
    _git(project, "init", "-q")
    files = {
        "pyproject.toml": (
            "[tool.pytest.ini_options]\npythonpath = ['src']\n"
            "filterwarnings = ['error']\n"
            "[tool.coverage.run]\nrelative_files = true\nsource = ['example']\nbranch = true\n"
            "[tool.coverage.report]\nfail_under = 90\n"
            "[tool.mutmut]\nsource_paths = ['src/example']\n"
            "only_mutate = ['src/example/__init__.py']\n"
            "pytest_add_cli_args_test_selection = ['tests']\n"
            "mutate_only_covered_lines = true\n"
            "pytest_add_cli_args = ['-o', 'addopts=-q']\n"
        ),
        "src/example/__init__.py": (
            'from typing import cast\ndef value(number):\n    return cast("int", number)\n'
            if noop
            else "def value(number):\n    return number + 1\n"
        ),
        "tests/test_example.py": (
            "from example import value\ndef test_value():\n"
            + ("    assert value(5) == 5\n" if noop else "    assert value(5) == 6\n")
        ),
    }
    if cleanup_error:
        files["tests/conftest.py"] = (
            "import os\ndef pytest_unconfigure(config):\n"
            "    if os.environ.get('MUTANT_UNDER_TEST', '').startswith('example.'):\n"
            "        raise RuntimeError('injected post-call cleanup failure')\n"
        )
    for name, content in files.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    for name in (
        "run_mutation_campaign.py",
        "replay_native_mutants.py",
        "native_mutation_witness.py",
    ):
        path = project / "scripts" / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes((root / "scripts" / name).read_bytes())
    _git(project, "add", ".")
    return project


@pytest.mark.parametrize(
    "noop,cleanup_error,expected,raw_exit",
    [
        (False, False, "killed", 1),
        (True, False, "survived", 0),
        (True, True, "infrastructure-error", 1),
    ],
)
def test_native_replay_distinguishes_body_failure_noop_and_cleanup(
    root: Path,
    tmp_path: Path,
    noop: bool,
    cleanup_error: bool,
    expected: str,
    raw_exit: int,
) -> None:
    if os.name != "posix" or importlib.util.find_spec("mutmut") is None:
        pytest.skip("requires POSIX and the lock-pinned optional mutation extra")
    if "MUTANT_UNDER_TEST" in os.environ:
        pytest.skip("native replay controls run separately, without nesting native campaigns")
    project = _project(root, tmp_path, noop=noop, cleanup_error=cleanup_error)
    output = tmp_path / "evidence"
    environment = os.environ.copy()
    environment.pop("PYTHONPATH", None)
    result = subprocess.run(
        [
            sys.executable,
            str(root / "scripts/replay_native_mutants.py"),
            "--root",
            str(project),
            "--output",
            str(output),
            "--workspace-parent",
            str(tmp_path / "workspaces"),
            "--repetitions",
            "1",
            "--budget-seconds",
            "60",
            "--mutant",
            "example.x_value__mutmut_1",
        ],
        cwd=project,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )
    assert result.returncode == (1 if cleanup_error else 0), result.stdout + result.stderr
    receipt = json.loads((output / "receipt.json").read_text())
    assert receipt["passed"] is (not cleanup_error)
    assert receipt["source_commit"] is None
    assert receipt["source_tree"] is None
    assert receipt["repetitions"][0]["selected_test_binding_errors"] == []
    assert receipt["repetitions"][0]["native_outcomes_outside_selection"] == {}
    trial = receipt["repetitions"][0]["mutants"][0]
    assert trial["native_exit_code"] == raw_exit
    assert trial["classification"] == expected
    witness = json.loads((output / trial["witness_path"]).read_text())
    assert any(call["target_calls"] > 0 for call in witness["calls"])
    assert witness["import_verified"] is True
    assert witness["generated_function_verified"] is True
    if cleanup_error:
        assert witness["raised"]["type"] == "RuntimeError"
        assert "post-call cleanup" in witness["raised"]["message"]
        assert all(call["outcome"] == "passed" for call in witness["calls"])
    elif noop:
        assert all(call["outcome"] == "passed" for call in witness["calls"])
    else:
        assert any(
            call["outcome"] == "failed" and call["target_calls"] > 0 for call in witness["calls"]
        )
    assert receipt["full_campaign"] is False
