"""Rights-traceability of committed sourced and derived data artifacts.

Every ``source_id`` referenced by a committed JSONL artifact under ``data/fixtures/``
or ``data/derived/`` must resolve to an explicit decision in
``data/sources/rights-ledger.json`` or be declared project-original on the record
itself. This keeps sourcing fail-closed: new sourced data cannot be added without
recording a compatible rights decision.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

PROJECT_ORIGINAL_PREFIX = "project-original"
SOURCED_DATA_GLOBS = ("data/fixtures/*.jsonl", "data/derived/*.jsonl")
RIGHTS_LEDGER_PATH = "data/sources/rights-ledger.json"
RIGHTS_LEDGER_SCHEMA_VERSION = "1.0.0"
RIGHTS_DECISIONS = frozenset(
    {
        "link-only-until-review",
        "author-controlled-derived-use",
        "redistributable",
        "derived-analysis-permitted",
        "licensed-adapter-use",
    }
)
# Bibliographic exports may retain fixity, never an arbitrary nested payload.
METADATA_FIELDS = frozenset(
    {
        "source_id",
        "record_id",
        "entry_id",
        "title",
        "author",
        "url",
        "published_at",
        "updated_at",
        "categories",
        "content_present",
        "content_sha256",
        "content_text",
        "rights_status",
    }
)


@dataclass(frozen=True, slots=True)
class RightsAuditPolicy:
    """Fail-closed resource budgets for local rights-ledger validation."""

    max_ledger_bytes: int = 1_000_000
    max_artifact_bytes: int = 10_000_000
    max_record_bytes: int = 1_000_000
    max_records: int = 100_000

    def __post_init__(self) -> None:
        for field_name in (
            "max_ledger_bytes",
            "max_artifact_bytes",
            "max_record_bytes",
            "max_records",
        ):
            if getattr(self, field_name) <= 0:
                raise ValueError(f"{field_name} must be positive")


@dataclass(frozen=True, slots=True)
class SourceRightsFinding:
    severity: str
    code: str
    message: str


@dataclass(frozen=True, slots=True)
class SourceRightsReport:
    passed: bool
    findings: tuple[SourceRightsFinding, ...] = ()
    artifact_count: int = 0


def _bounded_text(root: Path, path: Path, *, max_bytes: int, label: str) -> str:
    relative = path.relative_to(root)
    current = root
    for component in relative.parts:
        current /= component
        if current.is_symlink():
            raise ValueError(f"{label} must not contain a symbolic link: {current}")
    size = path.stat().st_size
    if size > max_bytes:
        raise ValueError(f"{label} exceeds byte limit ({size} > {max_bytes})")
    return path.read_text(encoding="utf-8")


def _ledger_decisions(project: Path, policy: RightsAuditPolicy) -> dict[str, str]:
    ledger_path = project / RIGHTS_LEDGER_PATH
    ledger: dict[str, object] = json.loads(
        _bounded_text(project, ledger_path, max_bytes=policy.max_ledger_bytes, label="ledger")
    )
    schema_version = ledger.get("schema_version")
    if schema_version != RIGHTS_LEDGER_SCHEMA_VERSION:
        raise ValueError(
            "unsupported rights-ledger schema "
            f"{schema_version!r}; expected {RIGHTS_LEDGER_SCHEMA_VERSION!r}"
        )
    raw_decisions = ledger.get("decisions")
    if not isinstance(raw_decisions, list):
        raise ValueError(f"{RIGHTS_LEDGER_PATH} must contain a decisions list")
    decisions: dict[str, str] = {}
    decision_items = cast(list[object], raw_decisions)
    for raw_item in decision_items:
        if not isinstance(raw_item, dict):
            raise ValueError("rights decision must be an object")
        item = cast(dict[str, object], raw_item)
        value = item.get("source_id")
        decision = item.get("decision")
        if (
            not isinstance(value, str)
            or not value.strip()
            or value in decisions
            or not isinstance(decision, str)
            or decision not in RIGHTS_DECISIONS
        ):
            raise ValueError("rights decision requires a unique source_id and supported decision")
        decisions[value] = decision
    return decisions


def _metadata_only(record: dict[str, object]) -> bool:
    if set(record) - METADATA_FIELDS or record.get("content_text") is not None:
        return False
    if record.get("rights_status") not in (None, "metadata-only", "link-only-until-review"):
        return False
    for name, value in record.items():
        if name == "categories":
            if not isinstance(value, list) or any(
                not isinstance(item, str) for item in cast(list[object], value)
            ):
                return False
        elif name == "content_present":
            if not isinstance(value, bool):
                return False
        elif value is not None and not isinstance(value, str):
            return False
    return True


def _data_artifacts(project: Path) -> list[Path]:
    artifacts: list[Path] = []
    for pattern in SOURCED_DATA_GLOBS:
        artifacts.extend(sorted(project.glob(pattern)))
    return artifacts


def audit_sourced_artifacts(
    project: str | Path, *, policy: RightsAuditPolicy | None = None
) -> SourceRightsReport:
    root = Path(project)
    selected_policy = policy or RightsAuditPolicy()
    decisions = _ledger_decisions(root, selected_policy)
    findings: list[SourceRightsFinding] = []
    record_count = 0
    for path in _data_artifacts(root):
        relative = path.relative_to(root).as_posix()
        content = _bounded_text(
            root,
            path,
            max_bytes=selected_policy.max_artifact_bytes,
            label=f"artifact {relative}",
        )
        for line_number, raw in enumerate(content.splitlines(), 1):
            if not raw.strip():
                continue
            record_bytes = len(raw.encode("utf-8"))
            if record_bytes > selected_policy.max_record_bytes:
                raise ValueError(
                    f"{relative}:{line_number} record exceeds byte limit "
                    f"({record_bytes} > {selected_policy.max_record_bytes})"
                )
            if record_count >= selected_policy.max_records:
                raise ValueError(
                    f"record count exceeds limit ({record_count + 1} > "
                    f"{selected_policy.max_records})"
                )
            record_raw: object = json.loads(raw)
            if not isinstance(record_raw, dict):
                raise ValueError(f"{relative}:{line_number} is not a JSON object")
            record = cast(dict[str, object], record_raw)
            record_count += 1
            source_id: object = record.get("source_id")
            rights_status: object = record.get("rights_status", "")
            if not isinstance(source_id, str):
                findings.append(
                    SourceRightsFinding(
                        "error",
                        "missing-source-id",
                        f"{relative}:{line_number} record has no string source_id",
                    )
                )
                continue
            if source_id in decisions:
                if decisions[source_id] == "link-only-until-review" and not _metadata_only(record):
                    findings.append(
                        SourceRightsFinding(
                            "error",
                            "rights-use-incompatible",
                            f"{relative}:{line_number} link-only source contains non-bibliographic content",
                        )
                    )
                continue
            if isinstance(rights_status, str) and rights_status.startswith(PROJECT_ORIGINAL_PREFIX):
                continue
            findings.append(
                SourceRightsFinding(
                    "error",
                    "unregistered-source",
                    f"{relative}:{line_number} source '{source_id}' has no rights decision "
                    "and is not declared project-original",
                )
            )
    return SourceRightsReport(
        passed=not any(item.severity == "error" for item in findings),
        findings=tuple(findings),
        artifact_count=record_count,
    )
