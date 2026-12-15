from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import tarfile
from pathlib import Path

import pytest
from jsonschema.exceptions import SchemaError, ValidationError

pytestmark = pytest.mark.contract

PATH = Path(__file__).resolve().parents[2] / "scripts/rehearse_contract_recovery.py"
SPEC = importlib.util.spec_from_file_location("contract_recovery", PATH)
assert SPEC is not None and SPEC.loader is not None
recovery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(recovery)


def _archive(rows):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w") as archive:
        for name, payload, kind in rows:
            member = tarfile.TarInfo(name)
            member.type = kind
            member.size = len(payload) if kind == tarfile.REGTYPE else 0
            if kind in {tarfile.SYMTYPE, tarfile.LNKTYPE}:
                member.linkname = "../../escape"
            archive.addfile(member, io.BytesIO(payload) if kind == tarfile.REGTYPE else None)
    return output.getvalue()


def _blob(payload):
    return hashlib.sha1(
        f"blob {len(payload)}\0".encode() + payload, usedforsecurity=False
    ).hexdigest()


def test_restored_bytes_match_independent_git_blob_identity():
    payload = b"tagged bytes\n"
    archive = _archive(
        [("benchmark/", b"", tarfile.DIRTYPE), ("benchmark/x.json", payload, tarfile.REGTYPE)]
    )
    assert recovery.verify_archive(archive, {"benchmark/x.json": _blob(payload)}) == {
        "benchmark/x.json": payload
    }


@pytest.mark.parametrize("name", ["../escape", "/escape", "a/../../escape", "a\\escape", "./x"])
def test_unsafe_paths_are_rejected_before_any_restore(name):
    archive = _archive([(name, b"x", tarfile.REGTYPE)])
    with pytest.raises(ValueError, match="unsafe"):
        recovery.verify_archive(archive, {name: _blob(b"x")})


@pytest.mark.parametrize(
    "kind", [tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.CHRTYPE, tarfile.FIFOTYPE]
)
def test_link_and_device_entries_cannot_escape_the_recovery_directory(kind):
    archive = _archive([("x", b"", kind)])
    with pytest.raises(ValueError, match="ordinary"):
        recovery.verify_archive(archive, {"x": _blob(b"")})


@pytest.mark.parametrize(
    "rows,expected,match",
    [
        ([("x", b"changed", tarfile.REGTYPE)], {"x": _blob(b"original")}, "differ"),
        ([("x", b"x", tarfile.REGTYPE)] * 2, {"x": _blob(b"x")}, "duplicate"),
        ([], {"x": _blob(b"x")}, "missing"),
        ([("y", b"y", tarfile.REGTYPE)], {"x": _blob(b"x")}, "unexpected"),
        ([("extra", b"", tarfile.DIRTYPE)], {"x": _blob(b"x")}, "unexpected"),
    ],
)
def test_tampered_missing_duplicate_and_extra_members_are_rejected(rows, expected, match):
    with pytest.raises(ValueError, match=match):
        recovery.verify_archive(_archive(rows), expected)


def test_archive_resource_limits(monkeypatch):
    payload = _archive([("x", b"ab", tarfile.REGTYPE)])
    with pytest.raises(ValueError, match="nonempty"):
        recovery.verify_archive(payload, {})
    monkeypatch.setattr(recovery, "MAX_FILE_BYTES", 1)
    with pytest.raises(ValueError, match="member exceeds"):
        recovery.verify_archive(payload, {"x": _blob(b"ab")})
    monkeypatch.setattr(recovery, "MAX_ARCHIVE_BYTES", len(payload) - 1)
    with pytest.raises(ValueError, match="archive exceeds"):
        recovery.verify_archive(payload, {"x": _blob(b"ab")})


def test_real_retained_contracts_validate_and_required_fields_fail(root: Path):
    files = {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in (root / "benchmark/schemas").glob("*.schema.json")
    }
    for path in (
        "benchmark/tasks/public-anchor.jsonl",
        "data/fixtures/historical-observations.jsonl",
    ):
        files[path] = (root / path).read_bytes()
    result = recovery.validate_restored_contracts(files)
    assert result["schemas_validated"] >= 16
    assert sum(row["accepted"] for row in result["fixtures"]) == 33
    assert sum(row["rejected"] for row in result["fixtures"]) == 33
    files["benchmark/tasks/public-anchor.jsonl"] = b'{"task_id":"incomplete"}\n'
    with pytest.raises(ValidationError):
        recovery.validate_restored_contracts(files)


def test_schema_recovery_cannot_resolve_external_references():
    for value in ({"$ref": "https://example.invalid/schema"}, {"$defs": [{"$dynamicRef": "x"}]}):
        with pytest.raises(ValueError, match="external"):
            recovery._local_references_only(value)
    recovery._local_references_only({"$defs": {"x": {}}, "$ref": "#/$defs/x"})
    with pytest.raises(ValueError, match="no contract"):
        recovery.validate_restored_contracts({})


def test_empty_retained_fixture_cannot_produce_recovery_success(root: Path):
    names = (
        "benchmark/schemas/benchmark-task.schema.json",
        "benchmark/schemas/historical-observation.schema.json",
        "benchmark/tasks/public-anchor.jsonl",
        "data/fixtures/historical-observations.jsonl",
    )
    files = {name: (root / name).read_bytes() for name in names}
    files["benchmark/tasks/public-anchor.jsonl"] = b"\n"
    with pytest.raises(ValueError, match="must not be empty"):
        recovery.validate_restored_contracts(files)


def test_malformed_schema_is_not_a_recovery_success():
    files = {"benchmark/schemas/invalid.schema.json": json.dumps({"type": "invalid"}).encode()}
    with pytest.raises(SchemaError):
        recovery.validate_restored_contracts(files)
