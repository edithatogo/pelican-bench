from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/compare_contract_recovery.py"


def _module():
    spec = importlib.util.spec_from_file_location("contract_recovery_comparison", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _receipts(root: Path):
    reference = json.loads(
        (
            root / "benchmark/evidence/completion-2026-12-15/t02-tagged-source-recovery.json"
        ).read_text()
    )
    observed = copy.deepcopy(reference)
    observed["environment"] = {"python": "3.14.11", "platform": "separate-test-environment"}
    return reference, observed


def test_environment_difference_keeps_exact_recovery_identity_without_human_claim(root: Path):
    reference, observed = _receipts(root)
    result = _module().compare_receipts(reference, observed)
    assert result["status"] == "tagged-source-recovery-matches-reference"
    assert result["files_verified"] == 19
    assert result["schemas_validated"] == 16
    assert result["records_accepted"] == result["malformed_records_rejected"] == 33
    assert result["independent_human_acceptance"] is False
    assert result["published_release_package_recovered"] is False
    assert result["reference_environment"] != result["observed_environment"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("commit", "0" * 40),
        ("archive_sha256", "0" * 64),
        ("script_sha256", "0" * 64),
        ("files", []),
        ("validation", {}),
        ("independent_operator", True),
        ("published_release_package_recovered", True),
        ("evidence_level", "E4"),
    ],
)
def test_changed_identity_or_promoted_claim_cannot_pass(root: Path, field: str, value):
    reference, observed = _receipts(root)
    observed[field] = value
    with pytest.raises(ValueError, match=field):
        _module().compare_receipts(reference, observed)


def test_boolean_cannot_be_replaced_with_equal_integer(root: Path):
    reference, observed = _receipts(root)
    observed["independent_operator"] = 0
    with pytest.raises(ValueError, match="independent_operator"):
        _module().compare_receipts(reference, observed)


def test_missing_or_empty_receipts_cannot_establish_recovery(root: Path):
    reference, observed = _receipts(root)
    del observed["tree"]
    with pytest.raises(ValueError, match="tree"):
        _module().compare_receipts(reference, observed)
    with pytest.raises(ValueError, match="schema_version"):
        _module().compare_receipts({}, {})


def test_reference_bytes_are_bound_to_reviewed_hash(tmp_path: Path, root: Path):
    reference, observed = _receipts(root)
    reference_path = tmp_path / "reference.json"
    observed_path = tmp_path / "observed.json"
    reference_path.write_text(json.dumps(reference))
    observed_path.write_text(json.dumps(observed))
    expected_hash = hashlib.sha256(reference_path.read_bytes()).hexdigest()
    result = _module().verify(reference_path, observed_path, expected_hash)
    assert result["reference_receipt_sha256"] == expected_hash
    assert (
        result["observed_receipt_sha256"] == hashlib.sha256(observed_path.read_bytes()).hexdigest()
    )
    reference_path.write_text(json.dumps(reference) + "\n")
    with pytest.raises(ValueError, match="reference receipt hash"):
        _module().verify(reference_path, observed_path, expected_hash)


def test_duplicate_json_members_are_rejected(tmp_path: Path):
    path = tmp_path / "receipt.json"
    path.write_text('{"status":"failed","status":"passed"}')
    with pytest.raises(ValueError, match="duplicate"):
        _module().read_receipt(path)


def test_historical_recovery_script_is_bound_to_the_original_receipt(root: Path):
    reference, _ = _receipts(root)
    assert (
        hashlib.sha256((root / "scripts/rehearse_contract_recovery.py").read_bytes()).hexdigest()
        == (reference["script_sha256"])
    )
