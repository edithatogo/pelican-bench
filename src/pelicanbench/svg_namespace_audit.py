"""Proposed explicit SVG element-namespace diagnostic, outside frozen scoring.

This audits the restricted standalone SVG profile, not every valid SVG extension
or attribute. It neither rewrites input nor grants safety, validity or eligibility.
"""

from __future__ import annotations

from io import StringIO
from typing import Any

from defusedxml import ElementTree as DefusedET
from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import ParseError

from .io import content_hash

SVG_NAMESPACE = "http://www.w3.org/2000/svg"
MAX_SOURCE_BYTES = 2_000_000
MAX_ELEMENTS = 10_000
MAX_DEPTH = 128
MAX_FINDINGS = 64


def audit_svg_namespaces(svg: str) -> dict[str, Any]:
    """Inspect explicit element namespaces with bounded streaming XML parsing.

    Missing namespaces remain a diagnostic even where the legacy renderer accepts
    the document. A conforming namespace does not establish a valid or safe SVG.
    """
    if not isinstance(svg, str):
        raise ValueError("namespace audit requires text")
    if not svg or len(svg) > MAX_SOURCE_BYTES:
        raise ValueError("namespace audit source is empty or exceeds its byte limit")
    try:
        encoded = svg.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("namespace audit requires valid UTF-8 text") from exc
    if len(encoded) > MAX_SOURCE_BYTES:
        raise ValueError("namespace audit source is empty or exceeds its byte limit")
    report: dict[str, Any] = {
        "schema_version": "pelicanbench.svg-namespace-candidate.v1",
        "source_sha256": content_hash(encoded),
        "source_bytes": len(encoded),
        "complete": False,
        "element_namespaces_match": None,
        "elements_examined": 0,
        "finding_count": 0,
        "findings": [],
        "evidence_level": "E2",
        "diagnostic_only": True,
        "normative_policy_changed": False,
        "judge_eligibility_granted": False,
        "human_promotion_required": True,
    }
    findings: list[dict[str, Any]] = report["findings"]
    depth = 0
    try:
        with StringIO(svg) as stream:
            events = DefusedET.iterparse(
                stream,
                events=("start", "end"),
                forbid_dtd=True,
                forbid_entities=True,
                forbid_external=True,
            )
            for event, element in events:
                if event == "end":
                    depth -= 1
                    element.clear()
                    continue
                depth += 1
                index = report["elements_examined"]
                if index >= MAX_ELEMENTS or depth > MAX_DEPTH:
                    report["error"] = "element-or-depth-limit-exceeded"
                    return report
                report["elements_examined"] += 1
                tag = str(element.tag)
                namespace, local_name = tag[1:].split("}", 1) if tag.startswith("{") else ("", tag)
                code = (
                    "root-not-svg"
                    if index == 0 and local_name != "svg"
                    else "missing-svg-namespace"
                    if not namespace
                    else "foreign-element-namespace"
                    if namespace != SVG_NAMESPACE
                    else None
                )
                if code is not None:
                    report["finding_count"] += 1
                    if len(findings) < MAX_FINDINGS:
                        findings.append(
                            {
                                "code": code,
                                "element_index": index,
                                "local_name_excerpt": local_name[:64],
                                "namespace_excerpt": namespace[:160],
                            }
                        )
    except (ParseError, DefusedXmlException) as exc:
        report["error"] = type(exc).__name__
        return report
    report["complete"] = True
    report["element_namespaces_match"] = report["finding_count"] == 0
    return report


__all__ = ["audit_svg_namespaces"]
