from __future__ import annotations

import hashlib
from copy import deepcopy

import pytest

from pelicanbench.svg import inspect_svg
from pelicanbench.svg_namespace_audit import (
    MAX_DEPTH,
    MAX_ELEMENTS,
    MAX_FINDINGS,
    MAX_SOURCE_BYTES,
    SVG_NAMESPACE,
    audit_svg_namespaces,
)

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("prefix", ["", "v:"])
def test_default_and_prefixed_svg_namespaces_are_equivalent(prefix: str) -> None:
    declaration = "xmlns:v" if prefix else "xmlns"
    svg = f'<{prefix}svg {declaration}="{SVG_NAMESPACE}"><{prefix}rect /></{prefix}svg>'
    result = audit_svg_namespaces(svg)
    assert result["complete"] and result["element_namespaces_match"]
    assert result["elements_examined"] == 2 and result["finding_count"] == 0
    assert result["source_sha256"] == "sha256:" + hashlib.sha256(svg.encode()).hexdigest()
    assert result["normative_policy_changed"] is False
    assert result["judge_eligibility_granted"] is False
    assert result["human_promotion_required"] is True


@pytest.mark.parametrize(
    "namespace", ["http://www.w3.org/23/2000/svg", "https://www.w3.org/2000/svg"]
)
def test_wrong_namespace_is_detected_without_rewriting_legacy_result(namespace: str) -> None:
    svg = f'<svg xmlns="{namespace}" width="4" height="4"><rect width="4" height="4"/></svg>'
    before = deepcopy(inspect_svg(svg))
    result = audit_svg_namespaces(svg)
    assert result["complete"] and result["element_namespaces_match"] is False
    assert result["finding_count"] == 2
    assert {item["code"] for item in result["findings"]} == {"foreign-element-namespace"}
    assert inspect_svg(svg) == before
    assert before.valid is True  # Retain the frozen r10 diagnostic limitation.


def test_namespace_reset_and_foreign_child_are_visible() -> None:
    svg = f'<svg xmlns="{SVG_NAMESPACE}"><g xmlns=""><rect/></g><x:circle xmlns:x="urn:foreign"/></svg>'
    result = audit_svg_namespaces(svg)
    assert result["finding_count"] == 3
    assert [item["code"] for item in result["findings"]] == [
        "missing-svg-namespace",
        "missing-svg-namespace",
        "foreign-element-namespace",
    ]


def test_namespace_audit_is_not_a_security_or_svg_schema_gate() -> None:
    svg = f'<svg xmlns="{SVG_NAMESPACE}"><script>alert(1)</script></svg>'
    result = audit_svg_namespaces(svg)
    assert result["element_namespaces_match"] is True
    assert inspect_svg(svg).valid is False
    assert result["judge_eligibility_granted"] is False


@pytest.mark.parametrize(
    "source", ["<svg>", "<!DOCTYPE svg><svg/>", '<!DOCTYPE svg [<!ENTITY x "x">]><svg>&x;</svg>']
)
def test_invalid_or_active_xml_does_not_complete(source: str) -> None:
    result = audit_svg_namespaces(source)
    assert result["complete"] is False
    assert result["element_namespaces_match"] is None
    assert result["error"]


def test_root_name_and_legacy_unqualified_form_are_diagnostics() -> None:
    wrong = audit_svg_namespaces(f'<rect xmlns="{SVG_NAMESPACE}"/>')
    assert wrong["findings"][0]["code"] == "root-not-svg"
    missing = audit_svg_namespaces("<svg><rect/></svg>")
    assert missing["finding_count"] == 2
    assert missing["findings"][0]["code"] == "missing-svg-namespace"


def test_bounds_stop_streaming_and_cap_diagnostic_volume() -> None:
    deep = "<svg>" + "<g>" * MAX_DEPTH + "</g>" * MAX_DEPTH + "</svg>"
    assert audit_svg_namespaces(deep)["complete"] is False
    wide = "<svg>" + "<g/>" * MAX_ELEMENTS + "</svg>"
    result = audit_svg_namespaces(wide)
    assert result["complete"] is False and result["elements_examined"] == MAX_ELEMENTS
    assert len(result["findings"]) == MAX_FINDINGS
    assert result["finding_count"] == MAX_ELEMENTS


def test_exact_element_and_depth_limits_complete() -> None:
    deep = "<svg>" + "<g>" * (MAX_DEPTH - 1) + "</g>" * (MAX_DEPTH - 1) + "</svg>"
    assert audit_svg_namespaces(deep)["complete"] is True
    wide = "<svg>" + "<g/>" * (MAX_ELEMENTS - 1) + "</svg>"
    assert audit_svg_namespaces(wide)["complete"] is True


@pytest.mark.parametrize(
    "source",
    [None, "", "\ud800", "x" * (MAX_SOURCE_BYTES + 1), "\U0001f600" * (MAX_SOURCE_BYTES // 2)],
    ids=["not-text", "empty", "surrogate", "oversized-ascii", "oversized-utf8"],
)
def test_invalid_text_or_byte_budget_is_rejected(source: str) -> None:
    with pytest.raises(ValueError):
        audit_svg_namespaces(source)


@pytest.mark.parametrize("character", ["x", "\U0001f600"], ids=["ascii", "utf8"])
def test_exact_source_byte_limit_is_admitted(character: str) -> None:
    prefix, suffix = f'<svg xmlns="{SVG_NAMESPACE}"><text>', "</text></svg>"
    remaining = MAX_SOURCE_BYTES - len((prefix + suffix).encode())
    count, remainder = divmod(remaining, len(character.encode()))
    source = prefix + character * count + "x" * remainder + suffix
    assert len(source.encode()) == MAX_SOURCE_BYTES
    result = audit_svg_namespaces(source)
    assert result["complete"] is True
    assert result["element_namespaces_match"] is True
    assert result["source_bytes"] == MAX_SOURCE_BYTES
