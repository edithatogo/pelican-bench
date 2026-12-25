from __future__ import annotations

import pytest

from pelicanbench.contracts import ContractDocument, verify_contract_payload
from pelicanbench.io import content_hash

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("payload", "expected_errors"),
    [
        ({"z": 2, "a": [{"score": 1}]}, ()),
        (
            {"z": "bad-z", "a": [{"score": "bad-a"}]},
            (
                "a/0/score: 'bad-a' is not of type 'integer'",
                "z: 'bad-z' is not of type 'integer'",
            ),
        ),
        ([], ("$: [] is not of type 'object'",)),
    ],
)
def test_contract_receipt_binds_payload_and_ordered_error_locations(
    payload: dict[str, object] | list[object], expected_errors: tuple[str, ...]
) -> None:
    contract = ContractDocument(
        contract_id="contract:diagnostic-fixture",
        schema_version="1.0.0",
        provider="synthetic-fixture",
        description="Benign verification-record control",
        request_schema={
            "type": "object",
            "properties": {
                "z": {"type": "integer"},
                "a": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"score": {"type": "integer"}},
                    },
                },
            },
        },
    )

    verification = verify_contract_payload(contract, "request", payload)

    assert verification.as_dict() == {
        "contract_id": contract.contract_id,
        "contract_digest": content_hash(contract.model_dump(mode="json")),
        "side": "request",
        "valid": not expected_errors,
        "errors": list(expected_errors),
        "payload_hash": content_hash(payload),
    }
