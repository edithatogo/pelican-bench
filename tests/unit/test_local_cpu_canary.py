from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import tarfile
from pathlib import Path

import pytest

from pelicanbench.io import content_hash
from pelicanbench.qualification import load_default_model_qualification_plan

PATH = Path(__file__).resolve().parents[2] / "scripts/run_local_cpu_canary.py"
SPEC = importlib.util.spec_from_file_location("local_cpu_canary", PATH)
assert SPEC is not None and SPEC.loader is not None
canary = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(canary)


def _environment(**changes):
    return {
        "GITHUB_ACTIONS": "true",
        "GITHUB_REPOSITORY": canary.REPOSITORY,
        "GITHUB_EVENT_NAME": "workflow_dispatch",
        "GITHUB_REF": "refs/heads/main",
        **changes,
    }


def _event():
    return {
        "repository": {"full_name": canary.REPOSITORY, "private": False},
        "pull_request": {
            "head": {"repo": {"full_name": canary.REPOSITORY}},
            "base": {"repo": {"full_name": canary.REPOSITORY}, "ref": "main"},
        },
    }


def test_only_explicit_main_dispatch_and_same_repository_pull_requests_are_admitted():
    canary.validate_actions_context(_environment(), _event())
    canary.validate_actions_context(
        _environment(GITHUB_EVENT_NAME="pull_request", GITHUB_REF="refs/pull/1/merge"), _event()
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"GITHUB_ACTIONS": "false"},
        {"GITHUB_REPOSITORY": "someone/fork"},
        {"GITHUB_EVENT_NAME": "push"},
        {"GITHUB_EVENT_NAME": "pull_request_target"},
        {"GITHUB_EVENT_NAME": "schedule"},
        {"GITHUB_REF": "refs/heads/other"},
    ],
)
def test_other_execution_contexts_are_rejected(changes):
    with pytest.raises(ValueError):
        canary.validate_actions_context(_environment(**changes), _event())


def test_forks_private_repositories_and_nonmain_targets_are_rejected():
    event = _event()
    event["pull_request"]["head"]["repo"]["full_name"] = "someone/fork"
    with pytest.raises(ValueError):
        canary.validate_actions_context(_environment(GITHUB_EVENT_NAME="pull_request"), event)
    event = _event()
    event["repository"]["private"] = True
    with pytest.raises(ValueError):
        canary.validate_actions_context(_environment(), event)
    event = _event()
    event["pull_request"]["base"]["ref"] = "other"
    with pytest.raises(ValueError):
        canary.validate_actions_context(_environment(GITHUB_EVENT_NAME="pull_request"), event)


def test_supplementary_definition_preserves_the_canonical_panel_and_task_set(root: Path):
    canonical = load_default_model_qualification_plan(root)
    before = content_hash(canonical)
    config, plan, settings = canary.build_definition(root)
    assert len(plan["cells"]) == 9
    assert plan["tasks"] == canonical["tasks"]
    assert plan["models"] == [canary.MODEL_ID]
    assert canary.MODEL_ID not in canonical["models"]
    assert content_hash(load_default_model_qualification_plan(root)) == before
    assert settings["base_url"] == "http://127.0.0.1:8080/v1"
    assert settings["api_key_environment"] is None
    assert settings["max_tokens"] == 2048
    assert settings["timeout_seconds"] == 480
    assert config["model"]["first_party"] is False
    assert config["model"]["status"] == "candidate"
    assert config["authorization"]["maximum_provider_cost_usd"] == 0


def test_download_verifies_exact_size_and_hash_before_promotion(tmp_path: Path, monkeypatch):
    payload = b"immutable fixture"
    record = {
        "url": "https://example.invalid/fixture",
        "filename": "fixture.bin",
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }
    monkeypatch.setattr(
        canary.urllib.request.OpenerDirector, "open", lambda *_args, **_kwargs: io.BytesIO(payload)
    )
    path = canary.download_verified(record, tmp_path)
    assert path.read_bytes() == payload
    monkeypatch.setattr(
        canary.urllib.request.OpenerDirector,
        "open",
        lambda *_args, **_kwargs: pytest.fail("cached artifact must be rehashed without network"),
    )
    assert canary.download_verified(record, tmp_path) == path
    path.write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="immutable identity"):
        canary.download_verified(record, tmp_path)


@pytest.mark.parametrize("payload", [b"short", b"longer than declared size", b"wrong bytes"])
def test_download_mismatch_preserves_no_false_complete_artifact(
    tmp_path: Path, monkeypatch, payload
):
    expected = b"right bytes"
    record = {
        "url": "https://example.invalid/fixture",
        "filename": "fixture.bin",
        "bytes": len(expected),
        "sha256": hashlib.sha256(expected).hexdigest(),
    }
    monkeypatch.setattr(
        canary.urllib.request.OpenerDirector, "open", lambda *_args, **_kwargs: io.BytesIO(payload)
    )
    with pytest.raises(ValueError, match=r"length|checksum"):
        canary.download_verified(record, tmp_path)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "destination",
    [
        "http://example.org/a",
        "ftp://example.org/a",
        "file:///etc/passwd",
        "https://user:pass@example.org/a",
    ],
)
def test_download_redirect_refuses_downgrade_and_embedded_credentials(destination):
    handler = canary.HTTPSOnlyRedirect()
    request = canary.urllib.request.Request("https://github.com/fixture")
    with pytest.raises(canary.urllib.error.URLError, match="HTTPS"):
        handler.redirect_request(request, None, 302, "Found", {}, destination)


def test_download_redirect_retains_https_signed_delivery():
    handler = canary.HTTPSOnlyRedirect()
    request = canary.urllib.request.Request("https://github.com/fixture")
    destination = "https://release-assets.githubusercontent.com/fixture?signature=public-fixture"
    redirected = handler.redirect_request(request, None, 302, "Found", {}, destination)
    assert redirected.full_url == destination


def _runtime_archive(path: Path, files):
    with tarfile.open(path, "w:gz") as archive:
        for name, payload in files:
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            info.mode = 0o755
            archive.addfile(info, io.BytesIO(payload))


def test_runtime_extraction_requires_one_binary_and_rejects_traversal(tmp_path: Path):
    archive = tmp_path / "runtime.tar.gz"
    _runtime_archive(archive, [("build/bin/llama-server", b"binary fixture")])
    binary = canary.extract_runtime(archive, tmp_path / "valid")
    assert binary.read_bytes() == b"binary fixture"
    _runtime_archive(archive, [("../escape", b"bad")])
    with pytest.raises(tarfile.FilterError):
        canary.extract_runtime(archive, tmp_path / "unsafe")
    assert not (tmp_path / "escape").exists()
    _runtime_archive(archive, [("a/llama-server", b"a"), ("b/llama-server", b"b")])
    with pytest.raises(ValueError, match="exactly one"):
        canary.extract_runtime(archive, tmp_path / "ambiguous")


def test_protocol_amendment_is_required_before_runtime_execution(root: Path, monkeypatch):
    # Exercise the real protocol prerequisite without requiring a Git commit in a unit test.
    class Result:
        stdout = ""

    monkeypatch.setattr(canary.subprocess, "run", lambda *_args, **_kwargs: Result())
    original = canary.read_json
    monkeypatch.setattr(
        canary,
        "read_json",
        lambda path: {"files": []} if path.name == "v1-study-lock.json" else original(path),
    )
    with pytest.raises(ValueError, match="protocol amendment"):
        canary._source_identity(root)


def test_supplementary_candidate_and_profile_are_separate_artifacts(root: Path):
    definition = json.loads((root / canary.CONFIG_PATH).read_text())
    profile = json.loads((root / canary.PROFILES_PATH).read_text())["profiles"][0]
    assert definition["model"]["runtime_profile"] == profile["profile_id"]
    assert definition["model"]["model_id"] in profile["model_ids"]
    assert "hermes" not in profile["profile_id"]
    assert (
        definition["artifacts"]["weights"]["sha256"]
        == "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5"
    )
    assert (
        definition["artifacts"]["runtime"]["sha256"]
        == "d7de277f65d7238fd8751d9e784e20a87e6db1b2c89204f0d042378ad310c805"
    )
