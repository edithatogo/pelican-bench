from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from pelicanbench.manifest import build_run_manifest
from pelicanbench.protocol import verify_study_protocol, write_study_protocol_lock


@pytest.fixture
def protocol_workspace(tmp_path: Path):
    protocol = tmp_path / "benchmark/protocol"
    protocol.mkdir(parents=True)
    (tmp_path / "candidate.json").write_text(json.dumps({"commitment": "sha256:" + "a" * 64}))
    (tmp_path / "data.json").write_text('{"value": 1}\n')
    (protocol / "amendments.jsonl").write_text("")
    spec = {
        "schema_version": "1.0.0",
        "protocol_revision": "review-test-r1",
        "candidate_release": "review-test",
        "candidate_commitment_path": "candidate.json",
        "amendments_path": "benchmark/protocol/amendments.jsonl",
        "files": ["data.json", "benchmark/protocol/lock-spec.json"],
    }
    (protocol / "lock-spec.json").write_text(json.dumps(spec))
    lock = write_study_protocol_lock(tmp_path, protocol / "lock.json")
    return tmp_path, json.loads(lock.read_text())


@pytest.mark.parametrize("mutation", ["empty", "omitted", "duplicate", "revision", "ledger"])
def test_protocol_requires_complete_bound_contract(protocol_workspace, mutation):
    root, original = protocol_workspace
    lock = deepcopy(original)
    if mutation == "empty":
        lock["files"] = []
    elif mutation == "omitted":
        lock["files"] = lock["files"][:1]
    elif mutation == "duplicate":
        lock["files"] = [lock["files"][0], lock["files"][0]]
    elif mutation == "revision":
        lock["protocol_revision"] = "unreviewed-revision"
    else:
        (root / "benchmark/protocol/amendments.jsonl").write_text('{"changed":true}\n')
    assert not verify_study_protocol(root, lock).valid


def test_protocol_accepts_complete_contract_and_detects_data_drift(protocol_workspace):
    root, lock = protocol_workspace
    assert verify_study_protocol(root, lock).valid
    (root / "data.json").write_text('{"value":2}\n')
    result = verify_study_protocol(root, lock)
    assert not result.valid
    assert result.mismatched_files == ("data.json",)


@pytest.mark.parametrize("unsafe", ["../outside.json", "/tmp/outside.json"])
def test_protocol_never_follows_paths_outside_workspace(protocol_workspace, unsafe):
    root, lock = protocol_workspace
    lock["files"][0]["path"] = unsafe
    with pytest.raises(ValueError, match=r"relative|escape|workspace"):
        verify_study_protocol(root, lock)


def test_run_identity_binds_environment_but_result_identity_compares_outputs(heritage):
    common = {
        "tasks": [heritage],
        "artifacts": [],
        "benchmark_release": heritage.benchmark_release,
        "benchmark_commit": "review",
        "model_id": "fixture/review",
        "model_revision": "1",
        "adapter_id": "fixture",
        "seed": 1,
        "configuration": {},
    }
    first = build_run_manifest(**common, environment_digest="environment-a")
    second = build_run_manifest(**common, environment_digest="environment-b")
    assert first.run_id != second.run_id
    assert first.result_hash == second.result_hash
