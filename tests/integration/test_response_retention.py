from __future__ import annotations

import json
from io import BytesIO
from urllib.error import URLError

import pytest

from pelicanbench.adapters import CallableAdapter, OpenAICompatibleAdapter, RetryingAdapter
from pelicanbench.campaign_worker import _reported_cost
from pelicanbench.io import content_hash, file_hash
from pelicanbench.qualification import DEFAULT_MODEL_GATES
from pelicanbench.qualification_runner import (
    run_model_qualification,
    verify_retained_model_qualification,
)
from pelicanbench.response_retention import (
    RedactedModelResponse,
    ResponseRetentionPolicy,
    capture_redacted_model_response,
    retain_model_response,
    verify_response_retention,
)
from pelicanbench.runner import run_benchmark

pytestmark = pytest.mark.integration


def _adapter(monkeypatch, body, policy, *, secret="", stream=False, stream_event_count=0):
    calls = []
    monkeypatch.setenv("PB_RESPONSE_TEST_KEY", secret)

    def response(request, *, timeout):
        calls.append(json.loads(request.data))
        message = body[len(calls) - 1] if isinstance(body, list) else body
        payload = {
            "choices": [{"message": {"content": message}, "finish_reason": "length"}],
            "usage": {"prompt_tokens": 24, "completion_tokens": 2048, "cost_usd": 0.0125},
            "stream_event_count": stream_event_count,
            "transport_only": "not-model-message",
        }
        raw = json.dumps(payload)
        if stream:
            raw = f"data: {raw}\n\ndata: [DONE]\n\n"
        handle = BytesIO(raw.encode())
        handle.status = 200
        return handle

    monkeypatch.setattr("urllib.request.urlopen", response)
    return OpenAICompatibleAdapter(
        "http://127.0.0.1:8080/v1",
        adapter_id="test/retention",
        model_id="test/model",
        model_revision="fixed-revision",
        api_key_environment="PB_RESPONSE_TEST_KEY",
        max_tokens=2048,
        stream=stream,
        response_retention=policy,
    ), calls


def _run(adapter, task, output, policy):
    return run_benchmark(
        [task],
        adapter,
        output_directory=output,
        seed=7,
        benchmark_commit="a" * 40,
        environment_digest="sha256:" + "b" * 64,
        continue_on_error=True,
        response_retention=policy,
    )


@pytest.mark.parametrize("complete", [False, True])
@pytest.mark.parametrize("stream", [False, True])
def test_redacted_message_is_retained_before_extraction_without_changing_outcome(
    heritage, valid_svg, tmp_path, monkeypatch, complete, stream
):
    secret = 'fixture-provider-key-"never-retain"'
    message = secret + "\n" + (valid_svg if complete else '<svg><path d="M0 0"')
    policy = ResponseRetentionPolicy()
    plain, plain_calls = _adapter(monkeypatch, message, None, secret=secret, stream=stream)
    previous = _run(plain, heritage, tmp_path / "previous", None)
    adapter, calls = _adapter(monkeypatch, message, policy, secret=secret, stream=stream)
    result = _run(adapter, heritage, tmp_path / "retained", policy)
    trial = result.trials[0]
    assert (trial.status, trial.error_type, trial.error_message, trial.attempts) == (
        previous.trials[0].status,
        previous.trials[0].error_type,
        previous.trials[0].error_message,
        previous.trials[0].attempts,
    )
    assert calls == plain_calls and len(calls) == 1
    assert result.scorecards == previous.scorecards
    metadata = trial.metadata if complete else trial.metadata["generation_metadata"]
    previous_metadata = (
        previous.trials[0].metadata
        if complete
        else previous.trials[0].metadata["generation_metadata"]
    )
    assert (
        metadata["usage"]
        == previous_metadata["usage"]
        == {"prompt_tokens": 24, "completion_tokens": 2048, "cost_usd": 0.0125}
    )
    assert metadata["finish_reason"] == "length"
    assert metadata["http_status"] == 200
    assert metadata["stream"] is stream
    assert metadata["stream_event_count"] == int(stream)
    # Failure diagnostics do not silently replace the campaign's reserved cost estimate.
    assert _reported_cost(trial.metadata) == (0.0125 if complete else None)
    record = trial.metadata["response_retention"]
    safe = message.replace(secret, "[REDACTED]")
    path = result.output_directory / record["path"]
    assert path.read_text() == safe
    assert record["status"] == "complete"
    assert trial.raw_response_hash == record["complete_content_hash"] == content_hash(safe)
    assert record["retained_sha256"] == file_hash(path)
    assert record["retained_bytes"] == record["complete_bytes"] == len(safe.encode())
    assert record["path"] in {item.path for item in result.manifest.artifacts}
    assert "response_retention" not in previous.manifest.configuration
    assert not (previous.output_directory / "responses").exists()
    for output in result.output_directory.rglob("*"):
        if output.is_file():
            data = output.read_bytes()
            assert secret.encode() not in data
            assert json.dumps(secret)[1:-1].encode() not in data
            assert b"not-model-message" not in data


def test_incomplete_svg_keeps_its_error_when_provider_metadata_is_malformed(
    heritage, tmp_path, monkeypatch
):
    policy = ResponseRetentionPolicy()
    adapter, calls = _adapter(
        monkeypatch, "<svg incomplete", policy, stream_event_count="not-an-integer"
    )
    result = _run(adapter, heritage, tmp_path, policy)
    trial = result.failures[0]
    assert len(calls) == trial.attempts == 1
    assert trial.error_type == "RuntimeError"
    assert trial.error_message == "model response did not contain a complete SVG document"
    assert trial.metadata["generation_metadata"]["stream_event_count"] == "not-an-integer"
    verify_response_retention(tmp_path, trial, policy, result.manifest.artifacts)


@pytest.mark.parametrize("recover", [False, True])
def test_retry_preserves_failed_attempt_metadata_without_claiming_aggregate_cost(
    heritage, valid_svg, tmp_path, monkeypatch, recover
):
    inner, calls = _adapter(
        monkeypatch, ["<svg first", "<svg second", valid_svg] if recover else "<svg", None
    )
    adapter = RetryingAdapter(inner, max_attempts=3 if recover else 2)
    result = _run(adapter, heritage, tmp_path, None)
    trial = result.trials[0]
    assert trial.status == ("success" if recover else "generation-failed")
    assert len(calls) == trial.attempts == (3 if recover else 2)
    assert len(trial.metadata["retry_errors"]) == 2
    history = trial.metadata["retry_generation_metadata"]
    assert [item["attempt"] for item in history] == [1, 2]
    assert all(item["generation_metadata"]["finish_reason"] == "length" for item in history)
    assert all(item["generation_metadata"]["usage"]["cost_usd"] == 0.0125 for item in history)
    assert _reported_cost(trial.metadata) == (0.0125 if recover else None)


@pytest.mark.parametrize(("failures", "history_lengths"), [(1, [1]), (3, [2, 1])])
def test_nested_retry_preserves_the_successful_inner_attempt_history(
    heritage, valid_svg, tmp_path, monkeypatch, failures, history_lengths
):
    inner, calls = _adapter(monkeypatch, ["<svg incomplete"] * failures + [valid_svg], None)
    adapter = RetryingAdapter(RetryingAdapter(inner, max_attempts=2), max_attempts=2)
    result = _run(adapter, heritage, tmp_path, None)
    trial = result.trials[0]
    assert trial.status == "success" and len(calls) == failures + 1
    history = trial.metadata["retry_generation_metadata"]
    assert [item["attempt"] for item in history] == list(range(1, len(history_lengths) + 1))
    assert [len(item["retry_generation_metadata"]) for item in history] == history_lengths
    assert all(
        entry["generation_metadata"]["finish_reason"] == "length"
        for item in history
        for entry in item["retry_generation_metadata"]
    )
    assert _reported_cost(trial.metadata) == 0.0125


def test_utf8_truncation_has_separate_prefix_and_complete_hashes(heritage, tmp_path, monkeypatch):
    policy = ResponseRetentionPolicy(max_bytes=7)
    message = "🦤" * 9 + "<svg"
    adapter, calls = _adapter(monkeypatch, message, policy)
    result = _run(adapter, heritage, tmp_path, policy)
    trial = result.trials[0]
    record = trial.metadata["response_retention"]
    assert trial.status == "generation-failed" and trial.error_type == "RuntimeError"
    assert len(calls) == trial.attempts == 1
    assert record["status"] == "truncated"
    assert record["retained_bytes"] == 4 and record["complete_bytes"] == len(message.encode())
    assert (tmp_path / record["path"]).read_text() == "🦤"
    assert record["complete_content_hash"] == content_hash(message)
    assert record["retained_sha256"] == content_hash("🦤".encode())
    verify_response_retention(tmp_path, trial, policy, result.manifest.artifacts)


@pytest.mark.parametrize("invalid_hash", [None, "", "sha256:" + "z" * 64, "sha256:" + "0" * 63])
def test_truncated_response_requires_a_complete_content_identity(
    heritage, tmp_path, monkeypatch, invalid_hash
):
    policy = ResponseRetentionPolicy(max_bytes=3)
    adapter, _ = _adapter(monkeypatch, "<svg incomplete response", policy)
    result = _run(adapter, heritage, tmp_path, policy)
    trial = result.trials[0].model_copy(deep=True, update={"raw_response_hash": invalid_hash})
    assert trial.metadata["response_retention"]["status"] == "truncated"
    trial.metadata["response_retention"]["complete_content_hash"] = invalid_hash
    with pytest.raises(ValueError, match="response"):
        verify_response_retention(tmp_path, trial, policy, result.manifest.artifacts)


@pytest.mark.parametrize("size", [True, 0, -1, 1048577, 1.5])
def test_retention_bound_is_explicit_and_strict(size):
    with pytest.raises(ValueError, match="retention"):
        ResponseRetentionPolicy(max_bytes=size)


def test_retention_requires_the_adapter_redaction_contract(heritage, tmp_path):
    def unexpected(task, seed):
        pytest.fail("unsupported adapter was invoked")

    with pytest.raises(ValueError, match="retention"):
        _run(CallableAdapter(unexpected), heritage, tmp_path, ResponseRetentionPolicy())
    assert not list(tmp_path.iterdir())


def test_residual_provider_credential_cannot_be_retained(heritage, tmp_path, monkeypatch):
    policy = ResponseRetentionPolicy()
    secret = "fixture-key-must-not-reach-disk"
    adapter, _ = _adapter(monkeypatch, secret + " <svg", policy, secret=secret)
    monkeypatch.setattr("pelicanbench.adapters._redact_provider_secret", lambda value, key: value)
    result = _run(adapter, heritage, tmp_path, policy)
    assert result.failures[0].metadata["response_retention"]["status"] == "unavailable"
    assert not (tmp_path / "responses").exists()
    assert all(
        secret.encode() not in path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()
    )


def test_response_directory_symlink_is_rejected_before_provider_call(
    heritage, tmp_path, monkeypatch
):
    policy = ResponseRetentionPolicy()
    adapter, calls = _adapter(monkeypatch, "<svg", policy)
    outside = tmp_path / "outside"
    outside.mkdir()
    root = tmp_path / "run"
    root.mkdir()
    (root / "responses").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="retention"):
        _run(adapter, heritage, root, policy)
    assert calls == [] and list(outside.iterdir()) == []


def test_no_model_message_is_explicitly_unavailable(heritage, tmp_path, monkeypatch):
    policy = ResponseRetentionPolicy()
    secret = "fixture-provider-key-without-response"
    adapter, _ = _adapter(monkeypatch, "unused", policy, secret=secret)
    calls = []

    def unavailable(request, *, timeout):
        calls.append(request.full_url)
        raise URLError(secret)

    monkeypatch.setattr("urllib.request.urlopen", unavailable)
    result = _run(adapter, heritage, tmp_path, policy)
    trial = result.trials[0]
    assert len(calls) == trial.attempts == 1
    assert trial.status == "generation-failed" and trial.raw_response_hash is None
    assert trial.metadata["response_retention"]["status"] == "unavailable"
    assert "[REDACTED]" in trial.error_message
    assert not (tmp_path / "responses").exists()
    verify_response_retention(tmp_path, trial, policy, result.manifest.artifacts)
    invented = trial.model_copy(update={"raw_response_hash": content_hash("invented")})
    with pytest.raises(ValueError, match="unavailable"):
        verify_response_retention(tmp_path, invented, policy, result.manifest.artifacts)


def test_redaction_precedes_byte_truncation(heritage, tmp_path, monkeypatch):
    policy = ResponseRetentionPolicy(max_bytes=4)
    secret = "fixture-provider-key-must-not-retain-even-a-prefix"
    adapter, _ = _adapter(monkeypatch, secret + " <svg", policy, secret=secret)
    result = _run(adapter, heritage, tmp_path, policy)
    record = result.trials[0].metadata["response_retention"]
    assert (tmp_path / record["path"]).read_text() == "[RED"
    assert record["complete_content_hash"] == content_hash("[REDACTED] <svg")
    assert record["status"] == "truncated"


def test_raw_producer_capture_requires_the_redaction_factory(tmp_path):
    policy = ResponseRetentionPolicy()
    capture = RedactedModelResponse(
        task_id="task",
        seed=7,
        body="unvalidated",
        complete_bytes=11,
        complete_content_hash=content_hash("unvalidated"),
        policy=policy,
    )
    with pytest.raises(ValueError, match="validated response capture"):
        retain_model_response(
            tmp_path,
            capture,
            trial_id="trial:" + "a" * 24,
            task_id="task",
            seed=7,
            policy=policy,
            allow_unavailable=False,
        )
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("symlink", [False, True])
def test_response_retention_never_replaces_existing_file_or_link(tmp_path, symlink):
    policy = ResponseRetentionPolicy()
    capture = capture_redacted_model_response(
        "safe message", credential="", task_id="task", seed=7, policy=policy
    )
    (tmp_path / "responses").mkdir()
    outside = tmp_path / "existing.txt"
    outside.write_text("existing evidence")
    destination = tmp_path / "responses" / ("trial_" + "a" * 24 + ".txt")
    if symlink:
        destination.symlink_to(outside)
    else:
        destination.write_text("existing evidence")
    with pytest.raises(FileExistsError):
        retain_model_response(
            tmp_path,
            capture,
            trial_id="trial:" + "a" * 24,
            task_id="task",
            seed=7,
            policy=policy,
            allow_unavailable=False,
        )
    assert destination.read_text() == outside.read_text() == "existing evidence"


@pytest.mark.parametrize(
    "field",
    [
        "path",
        "status",
        "complete_content_hash",
        "complete_bytes",
        "retained_sha256",
        "retained_bytes",
    ],
)
def test_retention_record_must_match_actual_bounded_bytes(heritage, tmp_path, monkeypatch, field):
    policy = ResponseRetentionPolicy()
    adapter, _ = _adapter(monkeypatch, "<svg", policy)
    result = _run(adapter, heritage, tmp_path, policy)
    trial = result.trials[0].model_copy(deep=True)
    record = trial.metadata["response_retention"]
    record[field] = {
        "path": "../outside.txt",
        "status": "truncated",
        "complete_content_hash": "sha256:" + "0" * 64,
        "complete_bytes": 100,
        "retained_sha256": "sha256:" + "0" * 64,
        "retained_bytes": 100,
    }[field]
    with pytest.raises(ValueError, match="response"):
        verify_response_retention(tmp_path, trial, policy, result.manifest.artifacts)


def test_nine_failed_cells_bind_retention_policy_and_detect_changed_body(
    heritage, tmp_path, monkeypatch
):
    policy = ResponseRetentionPolicy()
    adapter, calls = _adapter(monkeypatch, "<svg", policy)
    plan = {
        "benchmark_release": heritage.benchmark_release,
        "models": [adapter.model_id],
        "gates": dict(DEFAULT_MODEL_GATES),
        "cells": [
            {
                "cell_id": f"retained-{index}",
                "model_id": adapter.model_id,
                "task_id": heritage.task_id,
                "seed": index,
            }
            for index in range(9)
        ],
    }
    identity = {
        "benchmark_commit": "a" * 40,
        "environment_digest": "sha256:" + "b" * 64,
        "adapter_configuration_hash": content_hash({"fixture": 1}),
    }
    report = run_model_qualification(
        plan, [heritage], adapter, output=tmp_path, response_retention=policy, **identity
    )
    expected = {
        "model_id": adapter.model_id,
        "model_revision": adapter.model_revision,
        "adapter_id": adapter.adapter_id,
        **identity,
    }
    assert (
        verify_retained_model_qualification(
            plan, [heritage], output=tmp_path, response_retention=policy, **expected
        )
        == report
    )
    assert len(calls) == report["executed_cells"] == 9
    assert not report["results"][0]["qualified"]
    assert len(list(tmp_path.glob("runs/*/responses/*.txt"))) == 9
    with pytest.raises(ValueError, match="identity"):
        verify_retained_model_qualification(plan, [heritage], output=tmp_path, **expected)
    path = next(tmp_path.glob("runs/*/responses/*.txt"))
    path.write_text("changed")
    with pytest.raises(ValueError, match="artifact"):
        verify_retained_model_qualification(
            plan, [heritage], output=tmp_path, response_retention=policy, **expected
        )
