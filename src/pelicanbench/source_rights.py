"""Rights-traceability of committed sourced and derived data artifacts.

Every ``source_id`` referenced by a committed JSONL artifact under ``data/fixtures/``
or ``data/derived/`` must resolve to an explicit decision in
``data/sources/rights-ledger.json`` or be declared project-original on the record
itself. This keeps sourcing fail-closed: new sourced data cannot be added without
recording a compatible rights decision.

Candidate inventories may retain metadata without admitting their source. Actual
files under ``data/candidates/`` require recorded redistribution permission and
matching declared bytes; a candidate or release flag grants no exception.
An ``exact-candidate-inventory`` decision additionally binds the source, bundle
path and exact manifest bytes. It is not permission for other source content.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from itertools import islice
from pathlib import Path
from typing import cast
from urllib.parse import urlsplit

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
CANDIDATE_METADATA_FIELDS = frozenset(
    {
        "schema_version",
        "source_id",
        "license",
        "license_scope_url",
        "date_basis",
        "model_attribution",
        "retrieved_on",
        "admission_status",
        "current_source_ledger_decision",
        "release_eligible",
        "empirical_release_claim_permitted",
        "files",
        "retention_status",
        "raw_artifact_bytes_retained",
        "original_acquisition_revision",
        "original_inventory_sha256",
    }
)
CANDIDATE_FILE_FIELDS = frozenset(
    {
        "local_path",
        "previous_local_path",
        "byte_length",
        "sha256",
        "upstream_git_blob",
        "upstream_path",
        "upstream_revision",
        "url",
        "publication_commit_time",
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


@dataclass(frozen=True, slots=True)
class _CandidateInventoryScope:
    source_id: str
    manifest_path: str
    manifest_sha256: str


def _bounded_bytes(root: Path, path: Path, *, max_bytes: int, label: str) -> bytes:
    relative = path.relative_to(root)
    current = root
    for component in relative.parts:
        current /= component
        if current.is_symlink():
            raise ValueError(f"{label} must not contain a symbolic link: {current}")
    with path.open("rb") as handle:
        payload = handle.read(max_bytes + 1)
    if len(payload) > max_bytes:
        raise ValueError(f"{label} exceeds byte limit ({len(payload)} > {max_bytes})")
    return payload


def _bounded_text(root: Path, path: Path, *, max_bytes: int, label: str) -> str:
    return _bounded_bytes(root, path, max_bytes=max_bytes, label=label).decode("utf-8")


def _candidate_scope(item: dict[str, object], source_id: str) -> _CandidateInventoryScope | None:
    # In ledger 1.0.0, decision_receipt is reserved for the bounded candidate
    # contract. Its presence must not let removal of the scope pair downgrade an
    # accepted candidate decision into legacy source-wide permission.
    if not {"scope", "candidate_inventory", "decision_receipt"} & item.keys():
        return None  # Preserve the established unscoped ledger contract.
    if "decision_receipt" in item:
        receipt = item["decision_receipt"]
        if (
            not isinstance(receipt, str)
            or len(receipt.encode("utf-8")) > 1024
            or not receipt.endswith(".json")
            or receipt.startswith("/")
            or "\\" in receipt
            or any(part in {"", ".", ".."} for part in receipt.split("/"))
            or any(ord(char) < 32 or ord(char) == 127 for char in receipt)
        ):
            raise ValueError("candidate permission scope requires a confined JSON decision receipt")
    raw_inventory = item.get("candidate_inventory")
    if (
        item.get("scope") != "exact-candidate-inventory"
        or item.get("decision") != "redistributable"
        or not isinstance(raw_inventory, dict)
        or set(raw_inventory) != {"manifest_path", "manifest_sha256"}
    ):
        raise ValueError("candidate permission scope requires an exact inventory binding")
    inventory = cast(dict[str, object], raw_inventory)
    path, digest = inventory["manifest_path"], inventory["manifest_sha256"]
    if (
        not isinstance(path, str)
        or len(path.encode("utf-8")) > 1024
        or not path.startswith("data/candidates/")
        or not path.endswith("/manifest.json")
        or len(path.split("/")) < 4
        or "\\" in path
        or any(part in {"", ".", ".."} for part in path.split("/"))
        or any(ord(char) < 32 or ord(char) == 127 for char in path)
        or not isinstance(digest, str)
        or re.fullmatch(r"sha256:[0-9a-f]{64}", digest) is None
    ):
        raise ValueError("candidate permission scope requires a confined manifest and SHA-256")
    return _CandidateInventoryScope(source_id, path, digest)


def _ledger_decisions(
    project: Path, policy: RightsAuditPolicy
) -> tuple[dict[str, str], dict[str, _CandidateInventoryScope]]:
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
    scopes: dict[str, _CandidateInventoryScope] = {}
    scoped_paths: set[str] = set()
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
        scope = _candidate_scope(item, value)
        if scope is not None:
            if scope.manifest_path in scoped_paths:
                raise ValueError("candidate permission scope path must belong to one source")
            scopes[value] = scope
            scoped_paths.add(scope.manifest_path)
        decisions[value] = decision
    return decisions, scopes


def _plain_bibliographic_text(value: object, byte_limit: int) -> bool:
    """Bound metadata shape without claiming to determine source permissions."""
    if not isinstance(value, str):
        return False
    try:
        if len(value.encode("utf-8")) > byte_limit:
            return False
    except UnicodeEncodeError:
        return False
    return not (
        any(ord(char) < 32 or ord(char) == 127 for char in value)
        or re.search(r"<(?:[!?]|/?[A-Za-z])[^>]*>", value)
        or re.search(r"(?:^|\s)(?:data:[^\s,]*,|javascript:\S)", value, flags=re.IGNORECASE)
    )


def _bibliographic_scalar(name: str, value: object) -> bool:
    if value is None:
        return True
    byte_limit = {
        "title": 512,
        "author": 256,
        "url": 2048,
        "entry_id": 2048,
    }.get(name, 128)
    if not _plain_bibliographic_text(value, byte_limit):
        return False
    text = cast(str, value)
    if name == "content_sha256":
        return re.fullmatch(r"sha256:[0-9a-f]{64}", text) is not None
    if name == "url" and text:
        try:
            parsed = urlsplit(text)
            return (
                parsed.scheme in {"http", "https"}
                and bool(parsed.hostname)
                and parsed.username is None
                and parsed.password is None
                and not any(char.isspace() for char in text)
            )
        except ValueError:
            return False
    if name in {"published_at", "updated_at"}:
        try:
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
                date.fromisoformat(text)
                return True
            return datetime.fromisoformat(text).tzinfo is not None
        except ValueError:
            return False
    return True


def _metadata_only(record: dict[str, object]) -> bool:
    if set(record) - METADATA_FIELDS or record.get("content_text") is not None:
        return False
    if record.get("rights_status") not in (None, "metadata-only", "link-only-until-review"):
        return False
    for name, value in record.items():
        if name == "categories":
            if (
                not isinstance(value, list)
                or len(cast(list[object], value)) > 64
                or any(
                    not _plain_bibliographic_text(item, 128) for item in cast(list[object], value)
                )
            ):
                return False
        elif name == "content_present":
            if not isinstance(value, bool):
                return False
        elif not _bibliographic_scalar(name, value):
            return False
    return True


def _data_artifacts(project: Path) -> list[Path]:
    artifacts: list[Path] = []
    for pattern in SOURCED_DATA_GLOBS:
        artifacts.extend(sorted(project.glob(pattern)))
    return artifacts


def _candidate_scalar_metadata(record: dict[str, object], policy: RightsAuditPolicy) -> None:
    """Validate known scalar fields before allowing a metadata-only file entry."""
    for field, value in record.items():
        if field == "files":
            continue  # The caller separately validates this bounded list of file objects.
        if field in {
            "release_eligible",
            "empirical_release_claim_permitted",
            "raw_artifact_bytes_retained",
        }:
            if type(value) is not bool:
                raise ValueError("candidate metadata flags must be Boolean")
            continue
        if field == "byte_length":
            if type(value) is not int or not 0 < value <= policy.max_artifact_bytes:
                raise ValueError("candidate byte_length must be an integer within the byte limit")
            continue
        if value is None and field in {
            "current_source_ledger_decision",
            "local_path",
            "previous_local_path",
            "publication_commit_time",
        }:
            continue
        byte_limit = {
            "model_attribution": 512,
            "date_basis": 256,
            "url": 2048,
            "license_scope_url": 2048,
            "upstream_path": 1024,
            "local_path": 255,
            "previous_local_path": 255,
        }.get(field, 128)
        if (
            not isinstance(value, str)
            or not value.strip()
            or len(value.encode("utf-8")) > min(byte_limit, policy.max_record_bytes)
            or any(char in "<>" or ord(char) < 32 or ord(char) == 127 for char in value)
        ):
            raise ValueError("candidate metadata must contain bounded scalar strings")
        if field in {"model_attribution", "date_basis"}:
            if re.search(r"(?:data|javascript):", value, flags=re.IGNORECASE):
                raise ValueError("candidate attribution must be brief plain metadata")
        elif field in {
            "source_id",
            "admission_status",
            "retention_status",
            "current_source_ledger_decision",
        }:
            if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", value) is None:
                raise ValueError("candidate identifier must be a bounded metadata token")
        elif field == "license":
            if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,127}", value) is None:
                raise ValueError("candidate license must be a single SPDX-style identifier")
        elif field == "retrieved_on":
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is None:
                raise ValueError("candidate retrieval date must use ISO calendar-date syntax")
            try:
                date.fromisoformat(value)
            except ValueError as error:
                raise ValueError(
                    "candidate retrieval date must be a valid calendar date"
                ) from error
        elif field == "publication_commit_time":
            if (
                re.fullmatch(
                    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?"
                    r"(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)",
                    value,
                )
                is None
            ):
                raise ValueError("candidate publication timestamp must include an ISO time zone")
            try:
                datetime.fromisoformat(value)
            except ValueError as error:
                raise ValueError(
                    "candidate publication timestamp must be a valid instant"
                ) from error
        elif field in {"local_path", "previous_local_path", "upstream_path"}:
            if (
                "\\" in value
                or value.startswith("/")
                or any(part in {"", ".", ".."} for part in value.split("/"))
                or (field != "upstream_path" and "/" in value)
            ):
                raise ValueError("candidate paths must be bounded confined metadata paths")
        elif field in {"sha256", "original_inventory_sha256"}:
            if re.fullmatch(r"sha256:[0-9a-f]{64}", value) is None:
                raise ValueError("candidate digest must be a SHA-256 identity")
        elif field in {"upstream_git_blob", "upstream_revision", "original_acquisition_revision"}:
            if re.fullmatch(r"[0-9a-f]{40}", value) is None:
                raise ValueError("candidate Git identity must be an immutable 40-character digest")
        elif field in {"url", "license_scope_url"}:
            try:
                parsed = urlsplit(value)
            except ValueError as error:
                raise ValueError("candidate URL must be credential-free HTTPS") from error
            if (
                parsed.scheme != "https"
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
                or any(char.isspace() or ord(char) < 32 for char in value)
            ):
                raise ValueError("candidate URL must be credential-free HTTPS")


def _candidate_byte_findings(
    root: Path,
    policy: RightsAuditPolicy,
    decisions: dict[str, str],
    scopes: dict[str, _CandidateInventoryScope],
) -> tuple[list[SourceRightsFinding], int]:
    """A candidate directory is distributed by Git; its label grants no permission."""
    candidate_root = root / "data/candidates"
    for parent in (root / "data", candidate_root):
        if parent.is_symlink():
            raise ValueError("candidate source directories must not contain symbolic links")
    if not candidate_root.exists() and not scopes:
        return [], 0
    if candidate_root.exists() and not candidate_root.is_dir():
        raise ValueError("candidate inventory root must be a directory")
    paths = list(islice(candidate_root.rglob("*"), policy.max_records + 1))
    if len(paths) > policy.max_records:
        raise ValueError("candidate inventory exceeds record count limit")
    manifests: dict[Path, tuple[str, dict[str, dict[str, object]], bool]] = {}
    byte_files: list[Path] = []
    findings: list[SourceRightsFinding] = []
    scopes_by_path = {scope.manifest_path: scope for scope in scopes.values()}
    observed_paths: set[str] = set()
    entry_count = 0
    for path in sorted(paths):
        if path.is_symlink():
            raise ValueError("candidate artifacts must not contain symbolic links")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError("candidate artifacts must be regular files")
        if path.name != "manifest.json":
            byte_files.append(path)
            continue
        manifest_bytes = _bounded_bytes(
            root, path, max_bytes=policy.max_ledger_bytes, label="candidate manifest"
        )
        payload: object = json.loads(manifest_bytes.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("candidate manifest must be a metadata object")
        manifest = cast(dict[str, object], payload)
        source_id, entries = manifest.get("source_id"), manifest.get("files")
        if (
            set(manifest) - CANDIDATE_METADATA_FIELDS
            or manifest.get("schema_version") != "1.0.0"
            or not isinstance(source_id, str)
            or not source_id.strip()
            or not isinstance(entries, list)
        ):
            raise ValueError("candidate manifest must contain only a bounded metadata inventory")
        _candidate_scalar_metadata(manifest, policy)
        relative = path.relative_to(root).as_posix()
        observed_paths.add(relative)
        # Resolve both dimensions: relabelling an approved path to borrow another
        # source's permission, or moving this source to a new path, must fail.
        scope = scopes_by_path.get(relative) or scopes.get(source_id)
        if scope is not None and (
            scope.source_id != source_id
            or scope.manifest_path != relative
            or scope.manifest_sha256 != "sha256:" + hashlib.sha256(manifest_bytes).hexdigest()
        ):
            findings.append(
                SourceRightsFinding(
                    "error",
                    "candidate-authorization-scope-mismatch",
                    f"{relative} differs from its source's approved inventory scope",
                )
            )
        entry_count += len(cast(list[object], entries))
        if entry_count > policy.max_records:
            raise ValueError("candidate inventory exceeds aggregate record count limit")
        declared: dict[str, dict[str, object]] = {}
        for entry in cast(list[object], entries):
            if not isinstance(entry, dict):
                raise ValueError("candidate file metadata must be an object")
            item = cast(dict[str, object], entry)
            if set(item) - CANDIDATE_FILE_FIELDS:
                raise ValueError("candidate file metadata contains unsupported content")
            _candidate_scalar_metadata(item, policy)
            name = item.get("local_path")
            if name is None:
                continue
            if (
                not isinstance(name, str)
                or Path(name).name != name
                or name in {"", ".", "..", "manifest.json"}
                or name in declared
            ):
                raise ValueError("candidate file paths must be unique confined filenames")
            declared[name] = item
        manifests[path.parent] = (
            source_id,
            declared,
            manifest.get("retention_status") == "metadata-only",
        )
    for relative in sorted(set(scopes_by_path) - observed_paths):
        findings.append(
            SourceRightsFinding(
                "error",
                "candidate-authorization-scope-mismatch",
                f"{relative} approved candidate inventory is missing",
            )
        )
    for path in byte_files:
        relative = path.relative_to(root).as_posix()
        source_id, declared, metadata_only = manifests.get(path.parent, ("", {}, False))
        if decisions.get(source_id) != "redistributable":
            findings.append(
                SourceRightsFinding(
                    "error",
                    "candidate-rights-unrecorded",
                    f"{relative} candidate bytes lack a recorded redistribution decision",
                )
            )
            continue
        item = declared.get(path.name)
        if metadata_only or item is None:
            findings.append(
                SourceRightsFinding(
                    "error",
                    "candidate-inventory-mismatch",
                    f"{relative} raw bytes are outside the declared retained inventory",
                )
            )
            continue
        with path.open("rb") as handle:
            raw = handle.read(policy.max_artifact_bytes + 1)
        if len(raw) > policy.max_artifact_bytes:
            raise ValueError("candidate artifact exceeds byte limit")
        if (
            type(item.get("byte_length")) is not int
            or item["byte_length"] != len(raw)
            or item.get("sha256") != "sha256:" + hashlib.sha256(raw).hexdigest()
        ):
            findings.append(
                SourceRightsFinding(
                    "error",
                    "candidate-fixity-mismatch",
                    f"{relative} raw bytes differ from their declared length or digest",
                )
            )
    return findings, len(byte_files)


def audit_sourced_artifacts(
    project: str | Path, *, policy: RightsAuditPolicy | None = None
) -> SourceRightsReport:
    root = Path(project)
    selected_policy = policy or RightsAuditPolicy()
    decisions, scopes = _ledger_decisions(root, selected_policy)
    findings, record_count = _candidate_byte_findings(root, selected_policy, decisions, scopes)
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
                if (
                    decisions[source_id] == "link-only-until-review" or source_id in scopes
                ) and not _metadata_only(record):
                    findings.append(
                        SourceRightsFinding(
                            "error",
                            "rights-use-incompatible",
                            f"{relative}:{line_number} source permission does not cover this "
                            "non-bibliographic content",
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
