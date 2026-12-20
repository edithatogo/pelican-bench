from __future__ import annotations

import json
from io import BytesIO
from urllib.error import HTTPError, URLError

import pytest

from pelicanbench.adapters import OpenAICompatibleAdapter
from pelicanbench.runner import run_benchmark


@pytest.mark.parametrize("case", ["http-error", "url-error", "success", "incomplete"])
def test_provider_credential_echo_never_reaches_retained_artifacts(
    heritage, tmp_path, monkeypatch, case
):
    secret = 'unit-test-api-key-"never-retain"'
    monkeypatch.setenv("PELICAN_TEST_KEY", secret)

    def response(request, *, timeout):
        assert request.headers["Authorization"] == f"Bearer {secret}"
        if case == "http-error":
            raise HTTPError(
                request.full_url, 401, "denied", {}, BytesIO(json.dumps({"echo": secret}).encode())
            )
        if case == "url-error":
            raise URLError(f"provider echoed {secret}")
        payload = {
            "choices": [
                {
                    "message": {
                        "content": '<svg xmlns="http://www.w3.org/2000/svg"><text x="10" y="30">'
                        + secret
                        + ("</text></svg>" if case == "success" else "")
                    }
                }
            ],
            "usage": {secret: [secret, {"echo": secret}], "tokens": 3},
        }
        handle = BytesIO(json.dumps(payload).encode())
        handle.status = 200
        return handle

    monkeypatch.setattr("urllib.request.urlopen", response)
    adapter = OpenAICompatibleAdapter(
        "https://provider.invalid",
        adapter_id="test/provider",
        model_id="test/model",
        model_revision="revision-1",
        api_key_environment="PELICAN_TEST_KEY",
    )
    result = run_benchmark(
        [heritage],
        adapter,
        output_directory=tmp_path,
        seed=1,
        benchmark_commit="a" * 40,
        environment_digest="test-env",
        continue_on_error=True,
    )
    assert len(result.trials) == 1
    for path in tmp_path.rglob("*"):
        if path.suffix in {".json", ".jsonl", ".svg"}:
            text = path.read_text()
            assert secret not in text
            assert json.dumps(secret)[1:-1] not in text
    if case == "success":
        assert result.trials[0].metadata["credential_redacted"]
    elif case == "incomplete":
        assert result.failures[0].metadata["generation_metadata"]["credential_redacted"]
    else:
        assert "[REDACTED]" in result.failures[0].error_message
