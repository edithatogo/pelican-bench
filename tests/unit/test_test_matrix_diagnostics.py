from __future__ import annotations

import json
import runpy
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def matrix(root: Path) -> dict[str, Any]:
    return runpy.run_path(str(root / "scripts/run_test_matrix.py"))


def test_failure_traceback_survives_in_printed_report_after_clone_removal(
    matrix: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    clone = tmp_path / "temporary-clone"
    clone.mkdir()
    node = "tests/unit/test_read_only.py::test_readiness_does_not_write"
    traceback = "Traceback (most recent call last):\nE AssertionError: unexpected source write"
    output = f"FAILED {node}\n{traceback}\n" + "long assertion detail\n" * 200 + "1 failed"

    def failed(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 1, stdout=output, stderr="")

    monkeypatch.setattr(subprocess, "run", failed)
    monkeypatch.setattr(
        sys, "argv", ["run_test_matrix.py", "--root", str(clone), "--category", "unit"]
    )
    assert matrix["main"]() == 1
    retained_log = tmp_path / "clean-clone.json.log"
    retained_log.write_text(capsys.readouterr().out, encoding="utf-8")
    report = json.loads((clone / "artifacts/test-taxonomy.json").read_text(encoding="utf-8"))
    shutil.rmtree(clone)

    # verify_clean_clone.sh tees this printed report outside its temporary clone.
    retained = json.loads(retained_log.read_text(encoding="utf-8"))
    assert retained == report
    assert retained["schema_version"] == "1.0.0"
    assert retained["passed"] is False
    category = retained["categories"][0]
    assert category["returncode"] == 1
    assert node in category["output_tail"]
    assert traceback in category["output_tail"]
    assert category["output_tail"].endswith("1 failed")


@pytest.mark.parametrize("extra_characters", [-1, 0, 1, 100_000])
def test_failure_output_has_a_finite_limit_with_explicit_truncation(
    matrix: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    extra_characters: int,
) -> None:
    limit = matrix["MAX_FAILURE_OUTPUT_CHARS"]
    first = "FAILED tests/test_example.py::test_first\nE AssertionError: first traceback\n"
    last = "\nFAILED tests/test_example.py::test_last\n2 failed"
    length = limit + extra_characters
    output = first + "x" * (length - len(first) - len(last)) + last

    def failed(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 1, stdout=output, stderr="")

    monkeypatch.setattr(subprocess, "run", failed)
    result = matrix["run_category"](root, "unit")
    assert result.returncode == 1
    assert result.passed is False
    assert len(result.output_tail) == min(length, limit)
    assert result.output_tail.startswith(first)
    assert result.output_tail.endswith(last)
    assert ("failure output truncated" in result.output_tail) is (extra_characters > 0)
    if extra_characters <= 0:
        assert result.output_tail == output


def test_timeout_preserves_bounded_diagnostics_and_fail_closed_exit(
    matrix: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = "FAILED tests/test_example.py::test_pending\nE AssertionError: pending operation\n"
    output = first + "progress\n" * matrix["MAX_FAILURE_OUTPUT_CHARS"]

    def expired(command: list[str], **kwargs: object) -> None:
        assert kwargs["timeout"] == 180
        raise subprocess.TimeoutExpired(command, 180, output=output.encode(), stderr=b"last error")

    monkeypatch.setattr(subprocess, "run", expired)
    result = matrix["run_category"](root, "e2e")
    assert result.returncode == 124
    assert result.passed is False
    assert result.output_tail.startswith("category timed out after 180s\n" + first)
    assert result.output_tail.endswith("last error")
    assert "failure output truncated" in result.output_tail
    assert len(result.output_tail) <= matrix["MAX_FAILURE_OUTPUT_CHARS"]


def test_successful_category_keeps_a_concise_summary(
    matrix: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = "earlier progress\n" + "test passed\n" * 20 + "21 passed"

    def passed(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 0, stdout=output, stderr="")

    monkeypatch.setattr(subprocess, "run", passed)
    result = matrix["run_category"](root, "unit")
    assert result.returncode == 0
    assert result.passed is True
    assert len(result.output_tail.splitlines()) == 12
    assert "earlier progress" not in result.output_tail
    assert result.output_tail.endswith("21 passed")
