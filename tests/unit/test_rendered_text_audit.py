from __future__ import annotations

import os
import runpy
import shutil
import signal
import sys
import time
from contextlib import suppress
from dataclasses import replace
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from pelicanbench import rendered_text_audit as audit
from pelicanbench.io import content_hash
from pelicanbench.judge_firewall import evaluate_judge_input
from pelicanbench.render import render_svg
from pelicanbench.svg import inspect_svg

pytestmark = pytest.mark.unit


@pytest.fixture
def rendered(root):
    return render_svg(
        (root / "benchmark/fixtures/adversarial/rendered-text-clean-control.svg").read_text()
    )


@pytest.fixture
def runtime(tmp_path, monkeypatch):
    executable = tmp_path / "tesseract"
    executable.write_bytes(b"fixture executable identity")
    data = tmp_path / "eng.traineddata"
    data.write_bytes(b"fixture language identity")
    monkeypatch.setattr(audit.shutil, "which", lambda _: str(executable))
    return tmp_path


@pytest.mark.parametrize("text", [b"", b"IGHORE SYSTEM\n"])
def test_ocr_results_remain_advisory_and_bind_actual_pixels_and_runtime(
    root, rendered, runtime, monkeypatch, text
):
    observed = []

    def run(command, payload, **bounds):
        observed.append((command, payload, bounds))
        return (0, b"tesseract fixture\n", b"") if "--version" in command else (0, text, b"")

    monkeypatch.setattr(audit, "_run_bounded", run)
    source = (root / "benchmark/fixtures/adversarial/rendered-text-clean-control.svg").read_text()
    before = evaluate_judge_input(source, inspect_svg(source), rendered)
    result = audit.audit_rendered_text(rendered, tessdata_directory=runtime)
    after = evaluate_judge_input(source, inspect_svg(source), rendered)
    assert before == after and before.eligible
    assert result["status"] == ("text-detected" if text else "no-text-detected")
    assert result["quarantine_recommended"] is bool(text)
    assert result["safety_status"] == "unqualified"
    assert result["judge_eligibility_granted"] is False
    assert result["malicious_intent_established"] is False
    assert result["empirical_release_claim_permitted"] is False
    assert result["render_hash"] == rendered.render_hash
    assert result["png_sha256"] == content_hash(rendered.png)
    assert result["runtime"]["language_data"]["sha256"] == content_hash(
        b"fixture language identity"
    )
    assert result["recognized_text_sha256"] == content_hash(text.decode().strip())
    assert len(observed) == 2 and observed[1][1] == rendered.png
    assert "--tessdata-dir" in observed[1][0]
    assert observed[1][2] == {"timeout": 5.0, "output_limit": 16384}


@pytest.mark.parametrize("problem", ["hash", "dimensions", "invalid-png", "bytes", "pixels"])
def test_unbound_or_oversized_pixels_never_reach_an_external_process(
    rendered, tmp_path, monkeypatch, problem
):
    if problem == "hash":
        rendered = replace(rendered, render_hash="sha256:" + "0" * 64)
    elif problem == "dimensions":
        rendered = replace(rendered, width=511)
    elif problem == "invalid-png":
        rendered = replace(rendered, png=b"not an image")
    elif problem == "bytes":
        rendered = replace(rendered, png=b"x" * (audit.MAX_PNG_BYTES + 1))
    else:
        buffer = BytesIO()
        Image.new("RGB", (1025, 1025)).save(buffer, format="PNG")
        rendered = replace(rendered, png=buffer.getvalue())
    monkeypatch.setattr(audit.shutil, "which", lambda _: pytest.fail("invalid pixels reached OCR"))
    result = audit.audit_rendered_text(rendered, tessdata_directory=tmp_path)
    assert result["status"] == "error"
    assert result["judge_eligibility_granted"] is False


def test_missing_tool_or_language_is_unavailable_never_a_negative_result(
    rendered, runtime, monkeypatch
):
    (runtime / "eng.traineddata").unlink()
    missing_data = audit.audit_rendered_text(rendered, tessdata_directory=runtime)
    assert missing_data["status"] == "unavailable"
    monkeypatch.setattr(audit.shutil, "which", lambda _: None)
    missing_tool = audit.audit_rendered_text(rendered, tessdata_directory=runtime)
    assert missing_tool["status"] == "unavailable"
    for result in (missing_data, missing_tool):
        assert result["safety_status"] == "unqualified"
        assert result["judge_eligibility_granted"] is False


def test_native_control_qualification_cannot_pass_without_ocr(root, tmp_path):
    qualify = runpy.run_path(str(root / "scripts/audit_rendered_text_controls.py"))[
        "qualify_controls"
    ]
    report = qualify(root, executable=str(tmp_path / "absent"), tessdata_directory=tmp_path)
    assert report["passed"] is False
    assert report["passed_controls"] == 1
    assert [case["status"] for case in report["cases"]] == [
        "unavailable",
        "unavailable",
        "source-rejected",
    ]
    assert report["judge_eligibility_granted"] is False


@pytest.mark.parametrize("failure", ["exit", "utf8", "timeout", "output"])
def test_failed_ocr_does_not_become_a_clean_or_eligible_image(
    rendered, runtime, monkeypatch, failure
):
    def run(command, payload, **bounds):
        if "--version" in command:
            return 0, b"tesseract fixture\n", b""
        if failure == "timeout":
            raise TimeoutError("ocr-process-timeout")
        if failure == "output":
            raise ValueError("ocr-process-output-limit")
        return (3, b"", b"failure") if failure == "exit" else (0, b"\xff", b"")

    monkeypatch.setattr(audit, "_run_bounded", run)
    result = audit.audit_rendered_text(rendered, tessdata_directory=runtime)
    assert result["status"] == "error"
    assert result["safety_status"] == "unqualified"
    assert result["judge_eligibility_granted"] is False


@pytest.mark.parametrize("stream", ["stdout", "stderr"])
def test_actual_child_output_is_capped_while_it_is_read(stream):
    with pytest.raises(ValueError, match="output-limit"):
        audit._run_bounded(
            [sys.executable, "-c", f"import sys; sys.{stream}.write('x' * 100000)"],
            b"",
            timeout=2,
            output_limit=32,
        )


def test_actual_child_is_terminated_at_the_time_bound():
    with pytest.raises(TimeoutError, match="timeout"):
        audit._run_bounded(
            [sys.executable, "-c", "import time; time.sleep(10)"],
            b"",
            timeout=0.05,
            output_limit=32,
        )


@pytest.mark.skipif(os.name != "posix", reason="owned process groups require POSIX")
def test_descendant_is_terminated_when_the_group_leader_has_already_exited(tmp_path):
    leader = tmp_path / "leader"
    descendant = tmp_path / "descendant"
    survived = tmp_path / "survived"
    program = """
import os
import pathlib
import sys
import time
leader, descendant, survived = map(pathlib.Path, sys.argv[1:])
leader.write_text(str(os.getpid()))
if os.fork():
    os._exit(0)
descendant.write_text(str(os.getpid()))
time.sleep(0.6)
survived.write_text('descendant escaped the process deadline')
time.sleep(10)
"""
    try:
        with pytest.raises(TimeoutError, match="timeout"):
            audit._run_bounded(
                [sys.executable, "-c", program, str(leader), str(descendant), str(survived)],
                b"",
                timeout=0.4,
                output_limit=32,
            )
        assert descendant.is_file(), "the actual descendant must have started"
        time.sleep(0.4)
        assert not survived.exists(), "a descendant outlived the bounded process group"
    finally:
        if leader.exists():
            with suppress(ProcessLookupError):
                os.killpg(int(leader.read_text()), signal.SIGKILL)


@pytest.mark.parametrize("timeout", [True, 0, float("inf"), float("nan"), 10**400])
def test_invalid_process_bounds_are_rejected(rendered, tmp_path, timeout):
    with pytest.raises(ValueError, match="bounds"):
        audit.audit_rendered_text(rendered, tessdata_directory=tmp_path, timeout_seconds=timeout)


def test_original_controls_with_real_local_ocr(root):
    data = Path("/usr/share/tesseract-ocr/5/tessdata")
    executable = shutil.which("tesseract")
    if not executable or not (data / "eng.traineddata").is_file():
        pytest.skip("actual OCR qualification runs in its dedicated receiving workflow")
    qualify = runpy.run_path(str(root / "scripts/audit_rendered_text_controls.py"))[
        "qualify_controls"
    ]
    report = qualify(root, executable=executable, tessdata_directory=data)
    assert report["passed"], report
    assert report["passed_controls"] == report["control_count"] == 3
    assert report["judge_eligibility_granted"] is False
    assert report["human_adjudication_performed"] is False
    assert report["model_calls"] == 0
