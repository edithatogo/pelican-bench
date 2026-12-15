"""Bind primary bibliographic observations to exported CSL without promoting review."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Literal, Self
from urllib.parse import urlsplit

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from .io import content_hash, read_json


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PrimaryReferenceObservation(StrictModel):
    schema_version: Literal["pelicanbench.primary-reference-observation.v1"]
    source_id: str = Field(min_length=1)
    reference_url: str
    verification_url: str
    retrieved_at: AwareDatetime
    status: Literal["retrieved", "unavailable"]
    provider: Literal["primary-web-page", "primary-github-source"]
    response_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    http_status: int | None = Field(default=None, ge=100, le=599)
    observed_title: str | None = None
    observed_creator: str | None = None
    observed_published_on: date | None = None
    revision: str | None = Field(default=None, pattern=r"^[0-9a-f]{40}$")
    notes: tuple[str, ...] = ()
    human_review_performed: Literal[False]
    scientific_claims_verified: Literal[False]
    redistribution_decision: Literal[False]

    @model_validator(mode="after")
    def check_observation(self) -> Self:
        for value in (self.reference_url, self.verification_url):
            parsed = urlsplit(value)
            if (
                parsed.scheme != "https"
                or not parsed.hostname
                or parsed.username
                or parsed.password
            ):
                raise ValueError("reference evidence requires an uncredentialed HTTPS URL")
        if self.status == "retrieved" and not self.observed_title:
            raise ValueError("retrieved evidence requires an observed title")
        if self.status == "unavailable" and any(
            (self.observed_title, self.observed_creator, self.observed_published_on, self.revision)
        ):
            raise ValueError("unavailable evidence cannot contain observed metadata")
        if self.observed_published_on and self.observed_published_on > self.retrieved_at.date():
            raise ValueError("publication date follows the evidence retrieval")
        return self


class ReferenceEvidenceBinding(StrictModel):
    source_id: str = Field(min_length=1)
    csl_sha256: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    evidence_path: str
    evidence_sha256: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")


class ReferenceEvidencePacket(StrictModel):
    schema_version: Literal["pelicanbench.reference-evidence.v1"]
    scope: Literal["bibliographic-identity-and-metadata-only"]
    bindings: tuple[ReferenceEvidenceBinding, ...]


def build_reference_sidecar(
    project: Path, csl_records: list[dict[str, Any]], packet: dict[str, Any]
) -> dict[str, Any]:
    """Export SourceRight v1 state; a provider candidate is not scientific acceptance.

    Confidence 1.0 records exact URL/CSL/evidence binding only. It is not a calibrated
    estimate of factual accuracy. Retrieved records stay queued for bibliographic
    review; unavailable records remain unresolved and have no provider candidate.
    """
    supplied = ReferenceEvidencePacket.model_validate(packet)
    by_id = {str(record["id"]): record for record in csl_records}
    bindings = {item.source_id: item for item in supplied.bindings}
    if len(by_id) != len(csl_records) or len(bindings) != len(supplied.bindings):
        raise ValueError("duplicate reference or evidence binding")
    if set(by_id) != set(bindings):
        raise ValueError("every canonical reference must have exactly one evidence binding")
    allowed = (project / "publications/arxiv/reference-evidence").resolve()
    if not allowed.is_relative_to(project.resolve()):
        raise ValueError("reference evidence directory escapes the repository")
    references: dict[str, Any] = {}
    for source_id in sorted(by_id):
        record = by_id[source_id]
        binding = bindings[source_id]
        if content_hash(record) != binding.csl_sha256:
            raise ValueError(f"stale canonical reference binding: {source_id}")
        relative = Path(binding.evidence_path)
        path = project / relative
        if (
            relative.is_absolute()
            or ".." in relative.parts
            or path.is_symlink()
            or not path.resolve().is_relative_to(allowed)
            or not path.is_file()
            or path.stat().st_size > 65536
        ):
            raise ValueError("reference evidence path must be a bounded repository file")
        if content_hash(path.read_bytes()) != binding.evidence_sha256:
            raise ValueError(f"reference evidence bytes changed: {source_id}")
        observed = PrimaryReferenceObservation.model_validate(read_json(path))
        if observed.source_id != source_id or observed.reference_url != record.get("URL"):
            raise ValueError(f"observation does not bind the canonical reference: {source_id}")
        candidates: list[dict[str, Any]] = []
        conflicts: list[dict[str, Any]] = []
        if observed.status == "retrieved":
            data: dict[str, Any] = {
                "URL": observed.reference_url,
                "title": observed.observed_title,
                "verification_url": observed.verification_url,
                "response_sha256": observed.response_sha256,
                "scope": supplied.scope,
                "confidence_basis": "exact URL, canonical record and evidence-file binding only",
                "evidence_sha256": binding.evidence_sha256,
                "csl_sha256": binding.csl_sha256,
                "human_review_performed": False,
                "scientific_claims_verified": False,
                "redistribution_decision": False,
                "notes": list(observed.notes),
            }
            if observed.observed_creator:
                data["author"] = [{"literal": observed.observed_creator}]
            if observed.observed_published_on:
                day = observed.observed_published_on
                data["issued"] = {"date-parts": [[day.year, day.month, day.day]]}
            if observed.revision:
                data["revision"] = observed.revision
            candidates.append(
                {
                    "provider": observed.provider,
                    "confidence": 1.0,
                    "retrieved_at": observed.retrieved_at.isoformat(),
                    "data": data,
                }
            )
            for field in ("title", "author", "issued"):
                if field in data and record.get(field) != data[field]:
                    conflicts.append(
                        {
                            "field": field,
                            "canonical": record.get(field),
                            "candidate": data[field],
                            "provider": observed.provider,
                            "severity": "review",
                        }
                    )
        references[source_id] = {
            "extraction": {
                "source": binding.evidence_path,
                "original_text": f"Primary retrieval {observed.status}; bibliographic metadata only.",
                "span": binding.evidence_sha256,
            },
            "provider_candidates": candidates,
            "conflicts": conflicts,
            "review_status": "queued" if candidates else "unresolved",
            "review_decisions": [],
        }
    return {"schema_version": "sourceright.verification.v1", "references": references}
