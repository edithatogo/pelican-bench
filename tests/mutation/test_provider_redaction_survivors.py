"""Retained provider data must mask the whole credential without corrupting neighbors."""

from __future__ import annotations

from copy import deepcopy

import pytest

from pelicanbench.adapters import _redact_provider_secret

pytestmark = pytest.mark.mutation

# Synthetic credentials and their JSON string contents, without enclosing quotes.
# Spell both representations independently so the test does not repeat the slice
# whose off-by-one mutants survived the retained native campaign.
CREDENTIALS = (
    ('synthetic-"canary"', r"synthetic-\"canary\""),
    ("synthetic-\\canary", r"synthetic-\\canary"),
    ("synthetic-λ-canary", r"synthetic-\u03bb-canary"),
)


@pytest.mark.parametrize(("credential", "escaped"), CREDENTIALS)
@pytest.mark.parametrize("representation", ("literal", "json-escaped"))
def test_complete_credential_is_replaced_without_residual_characters(
    credential: str, escaped: str, representation: str
) -> None:
    echoed = credential if representation == "literal" else escaped
    text = f"prefix [{echoed}] middle [{echoed}] suffix"

    assert _redact_provider_secret(text, credential) == (
        "prefix [[REDACTED]] middle [[REDACTED]] suffix"
    )


@pytest.mark.parametrize(("credential", "escaped"), CREDENTIALS)
def test_nested_redaction_preserves_data_and_does_not_mutate_provider_input(
    credential: str, escaped: str
) -> None:
    value = {
        credential: [escaped, {"echo": credential, "count": 7}],
        "unrelated": [None, True, 1.25, "public metadata"],
    }
    before = deepcopy(value)

    assert _redact_provider_secret(value, credential) == {
        "[REDACTED]": ["[REDACTED]", {"echo": "[REDACTED]", "count": 7}],
        "unrelated": [None, True, 1.25, "public metadata"],
    }
    assert value == before


@pytest.mark.parametrize(("credential", "escaped"), CREDENTIALS)
def test_partial_lookalikes_remain_distinct_from_the_configured_credential(
    credential: str, escaped: str
) -> None:
    # These incomplete public strings are not the configured credential. A
    # truncated redaction pattern silently rewrites this unrelated metadata.
    value = {"missing-prefix": escaped[1:], "missing-suffix": escaped[:-1]}

    assert _redact_provider_secret(value, credential) == value
