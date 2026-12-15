"""Fixture-scale, explainable NLP/NER pipeline and idea coverage."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from .io import content_hash
from .timeutil import utc_now_iso

CORPUS_PIPELINE_VERSION = "0.2.0"
LEGACY_CORPUS_PIPELINE_VERSION = "0.1.0"

ENTITY_PATTERNS: dict[str, tuple[str, ...]] = {
    "ANIMAL": ("pelican", "flamingo", "heron", "stork", "bird"),
    "MOBILE_OBJECT": ("bicycle", "bike", "tuk-tuk", "scooter", "wheelchair"),
    "ANATOMY": ("bill", "pouch", "wing", "feet", "foot", "body", "silhouette"),
    "MECHANICS": ("wheel", "frame", "pedal", "handlebar", "saddle", "cabin"),
    "EVALUATION": ("recognisable", "criticised", "praised", "improved", "failed", "extra"),
    "AGENTIC": ("agent", "inspected", "contact sheet", "reference", "revision", "preserved"),
}
RELATION_PATTERNS = {
    "failed_contact": re.compile(r"(?:did not|not) contact", re.IGNORECASE),
    "disconnected_component": re.compile(r"disconnected", re.IGNORECASE),
    "improvement": re.compile(r"improv(?:e|ed|ement)", re.IGNORECASE),
    "regression": re.compile(r"introduced|extra|regress", re.IGNORECASE),
    "role_mismatch": re.compile(r"rather than|represented .* rather than", re.IGNORECASE),
}
CATEGORY_PATTERNS = {
    "anatomy": re.compile(r"bill|pouch|wing|feet|foot|anatom", re.IGNORECASE),
    "mechanics": re.compile(r"wheel|frame|pedal|handlebar|saddle|cabin", re.IGNORECASE),
    "interaction": re.compile(
        r"contact|riding|driving|driver|relation|above|on top", re.IGNORECASE
    ),
    "agentic": re.compile(r"agent|contact sheet|reference|revision|inspect", re.IGNORECASE),
}


def _spans(text: str, term: str) -> list[tuple[int, int]]:
    return [
        (match.start(), match.end())
        for match in re.finditer(rf"\b{re.escape(term)}\b", text, re.IGNORECASE)
    ]


def _document_identity(record: dict[str, Any], text: str) -> dict[str, Any]:
    source_id = record.get("source_id")
    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError("source_id must be a nonempty string")
    record_id = record.get("record_id", "content:" + content_hash(text))
    if not isinstance(record_id, str) or not record_id.strip():
        raise ValueError("record_id must be a nonempty string when supplied")
    return {
        "source_id": source_id,
        "record_id": record_id,
        "text_hash": content_hash(text),
        "identity_basis": "source-record-and-text" if "record_id" in record else "source-and-text",
        "source_span": {"start": 0, "end": len(text)},
        "pipeline_version": CORPUS_PIPELINE_VERSION,
    }


def annotate_document(
    record: dict[str, Any], *, pipeline_version: str = LEGACY_CORPUS_PIPELINE_VERSION
) -> dict[str, Any]:
    """Propose a document-level idea with content-bound source identity.

    Version 0.2.0 distinguishes documents and text revisions within a source. The
    content-derived record fallback does not establish independent publication
    identity. The API default remains 0.1.0 for the frozen benchmark CLI and
    historical callers. Its source-only IDs can collide and must not identify
    multi-document studies. The separate corpus CLI explicitly defaults to 0.2.0.
    """
    if pipeline_version not in {CORPUS_PIPELINE_VERSION, LEGACY_CORPUS_PIPELINE_VERSION}:
        raise ValueError(f"unsupported corpus pipeline version {pipeline_version!r}")
    if pipeline_version == CORPUS_PIPELINE_VERSION and not isinstance(record.get("text"), str):
        raise ValueError("text must be a string")
    text = str(record["text"])
    identity = (
        _document_identity(record, text) if pipeline_version == CORPUS_PIPELINE_VERSION else None
    )
    entities: list[dict[str, Any]] = []
    for label, terms in ENTITY_PATTERNS.items():
        for term in terms:
            for start, end in _spans(text, term):
                entities.append(
                    {"label": label, "text": text[start:end], "start": start, "end": end}
                )
    relations = [name for name, pattern in RELATION_PATTERNS.items() if pattern.search(text)]
    categories = [name for name, pattern in CATEGORY_PATTERNS.items() if pattern.search(text)]
    payload = {
        "source": record["source_id"],
        "categories": categories,
        "relations": relations,
    }
    idea_id = "idea:" + content_hash(payload)[7:19]
    annotation = {
        "annotation_id": f"ann:{record['source_id']}",
        "source_id": record["source_id"],
        "idea_id": idea_id,
        "category": categories[0] if categories else "other",
        "categories": categories,
        "text_hash": content_hash(text),
        "entities": entities,
        "relations": relations,
        "requirement_links": [],
        "confidence": 0.55,
        "review_status": "machine-proposed",
        "pipeline_version": LEGACY_CORPUS_PIPELINE_VERSION,
        "created_at": utc_now_iso(),
    }
    if identity is not None:
        annotation["legacy_ids"] = {
            "pipeline_version": LEGACY_CORPUS_PIPELINE_VERSION,
            "annotation_id": annotation["annotation_id"],
            "idea_id": annotation["idea_id"],
        }
        annotation.update(identity)
        annotation["annotation_id"] = "ann:" + content_hash(identity)[7:]
        annotation["idea_id"] = (
            "idea:"
            + content_hash(
                {
                    "annotation_id": annotation["annotation_id"],
                    "categories": categories,
                    "relations": relations,
                }
            )[7:]
        )
    return annotation


def corpus_summary(annotations: list[dict[str, Any]]) -> dict[str, Any]:
    entity_counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()
    relation_counts: Counter[str] = Counter()
    for annotation in annotations:
        entity_counts.update(entity["label"] for entity in annotation["entities"])
        category_counts.update(annotation.get("categories", []))
        relation_counts.update(annotation.get("relations", []))
    return {
        "documents": len(annotations),
        "entity_counts": dict(sorted(entity_counts.items())),
        "category_counts": dict(sorted(category_counts.items())),
        "relation_counts": dict(sorted(relation_counts.items())),
        "unmapped_ideas": sum(
            not annotation.get("requirement_links") for annotation in annotations
        ),
    }
