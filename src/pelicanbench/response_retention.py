"""Opt-in, bounded evidence for explicitly redacted model-message bodies.

The complete hash uses the runner's existing canonical-JSON string convention.
The retained hash addresses the actual UTF-8 file bytes, which may be a prefix.
This records model text only, never transport headers or request credentials.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from .io import content_hash
from .models import ArtifactRecord, TrialRecord

SCHEMA_VERSION = "redacted-model-message/1.0"
REDACTION_POLICY = "explicit-provider-credential/1.0"
MAX_RESPONSE_RETENTION_BYTES = 1024 * 1024
_VALIDATED_REDACTION = object()


@dataclass(frozen=True, slots=True)
class ResponseRetentionPolicy:
    max_bytes: int = 64 * 1024

    def __post_init__(self) -> None:
        if (
            type(self.max_bytes) is not int
            or not 1 <= self.max_bytes <= MAX_RESPONSE_RETENTION_BYTES
        ):
            raise ValueError("response retention requires a byte limit from 1 to 1048576")

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "max_bytes": self.max_bytes,
            "redaction_policy": REDACTION_POLICY,
            "overflow": "utf8-prefix-with-explicit-truncation",
        }


@dataclass(frozen=True, slots=True)
class RedactedModelResponse:
    task_id: str
    seed: int
    body: str
    complete_content_hash: str
    complete_bytes: int
    policy: ResponseRetentionPolicy
    _redaction_proof: object | None = field(default=None, init=False, repr=False, compare=False)

    @property
    def redaction_validated(self) -> bool:
        return self._redaction_proof is _VALIDATED_REDACTION


def capture_redacted_model_response(
    message: str,
    *,
    credential: str,
    task_id: str,
    seed: int,
    policy: ResponseRetentionPolicy,
) -> RedactedModelResponse:
    """Validate existing adapter redaction before keeping even a bounded prefix.

    The credential is used only for the residual check and is never stored in
    the capture. Callers must first run their existing provider redaction.
    """
    if credential and (credential in message or json.dumps(credential)[1:-1] in message):
        raise ValueError("provider response failed credential redaction")
    payload = message.encode("utf-8")
    captured = RedactedModelResponse(
        task_id=task_id,
        seed=seed,
        body=payload[: policy.max_bytes].decode("utf-8", errors="ignore"),
        complete_content_hash=content_hash(message),
        complete_bytes=len(payload),
        policy=policy,
    )
    object.__setattr__(captured, "_redaction_proof", _VALIDATED_REDACTION)
    return captured


def _response_path(trial_id: str) -> str:
    if re.fullmatch(r"trial:[0-9a-f]{24}", trial_id) is None:
        raise ValueError("response retention requires a canonical trial identity")
    return f"responses/{trial_id.replace(':', '_')}.txt"


def validate_response_destination(root: Path) -> None:
    if root.is_symlink() or (root / "responses").is_symlink():
        raise ValueError("response retention does not permit symlink destinations")


def _check_lengths(body: bytes, complete_bytes: Any, policy: ResponseRetentionPolicy) -> None:
    if (
        type(complete_bytes) is not int
        or complete_bytes < len(body)
        or len(body) > policy.max_bytes
        or (complete_bytes <= policy.max_bytes and complete_bytes != len(body))
        or (complete_bytes > policy.max_bytes and len(body) < max(0, policy.max_bytes - 3))
    ):
        raise ValueError("retained response lengths violate the declared bound")


def retain_model_response(
    root: Path,
    capture: object,
    *,
    trial_id: str,
    task_id: str,
    seed: int,
    policy: ResponseRetentionPolicy,
    allow_unavailable: bool,
) -> tuple[dict[str, Any], ArtifactRecord | None]:
    """Write only a typed capture to a fixed, new file within the caller's run."""
    if capture is None and allow_unavailable:
        return {
            "schema_version": SCHEMA_VERSION,
            "status": "unavailable",
            "reason": "no-redacted-model-message",
        }, None
    if not isinstance(capture, RedactedModelResponse) or (
        not capture.redaction_validated
        or capture.task_id != task_id
        or capture.seed != seed
        or capture.policy != policy
    ):
        raise ValueError("response retention requires a matching validated response capture")
    payload = capture.body.encode("utf-8")
    _check_lengths(payload, capture.complete_bytes, policy)
    if re.fullmatch(r"sha256:[0-9a-f]{64}", capture.complete_content_hash) is None or (
        capture.complete_bytes == len(payload)
        and capture.complete_content_hash != content_hash(capture.body)
    ):
        raise ValueError("retained response content identity is invalid")
    relative = _response_path(trial_id)
    validate_response_destination(root)
    # Directory descriptors and exclusive creation prevent a producer-supplied
    # path, symlink or existing file from redirecting or replacing this write.
    root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with suppress(FileExistsError):
            os.mkdir("responses", mode=0o700, dir_fd=root_fd)
        directory = os.open(
            "responses", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root_fd
        )
        try:
            descriptor = os.open(
                Path(relative).name,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                0o600,
                dir_fd=directory,
            )
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(directory)
    finally:
        os.close(root_fd)
    artifact = ArtifactRecord(
        path=relative, media_type="text/plain", sha256=content_hash(payload), bytes=len(payload)
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "status": "truncated" if len(payload) < capture.complete_bytes else "complete",
        "path": relative,
        "retained_sha256": artifact.sha256,
        "retained_bytes": artifact.bytes,
        "complete_content_hash": capture.complete_content_hash,
        "complete_bytes": capture.complete_bytes,
        "redaction_policy": REDACTION_POLICY,
    }, artifact


def verify_response_retention(
    root: Path,
    trial: TrialRecord,
    policy: ResponseRetentionPolicy,
    artifacts: Iterable[ArtifactRecord],
) -> None:
    """Verify retained bytes without treating a prefix as the complete response."""
    raw_record = trial.metadata.get("response_retention")
    if not isinstance(raw_record, dict):
        raise ValueError("retained response evidence is missing or malformed")
    record = cast("dict[str, Any]", raw_record)
    if record.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("retained response evidence is missing or malformed")
    response_artifacts = [item for item in artifacts if item.path.startswith("responses/")]
    if record.get("status") == "unavailable":
        if (
            record
            != {
                "schema_version": SCHEMA_VERSION,
                "status": "unavailable",
                "reason": "no-redacted-model-message",
            }
            or trial.status != "generation-failed"
            or trial.raw_response_hash is not None
            or response_artifacts
        ):
            raise ValueError("unavailable response evidence is inconsistent")
        return
    expected_path = _response_path(trial.trial_id)
    if (
        set(record)
        != {
            "schema_version",
            "status",
            "path",
            "retained_sha256",
            "retained_bytes",
            "complete_content_hash",
            "complete_bytes",
            "redaction_policy",
        }
        or record.get("path") != expected_path
        or record.get("redaction_policy") != REDACTION_POLICY
        or not isinstance(record.get("complete_content_hash"), str)
        or re.fullmatch(r"sha256:[0-9a-f]{64}", record["complete_content_hash"]) is None
        or len(response_artifacts) != 1
        or response_artifacts[0].path != expected_path
        or response_artifacts[0].media_type != "text/plain"
    ):
        raise ValueError("retained response artifact identity is inconsistent")
    validate_response_destination(root)
    path = root / expected_path
    if path.is_symlink() or not path.is_file() or path.stat().st_size > policy.max_bytes:
        raise ValueError("retained response must be a bounded internal file")
    with path.open("rb") as handle:
        payload = handle.read(policy.max_bytes + 1)
    _check_lengths(payload, record.get("complete_bytes"), policy)
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("retained response must contain valid UTF-8") from exc
    complete = len(payload) == record["complete_bytes"]
    if (
        type(record.get("retained_bytes")) is not int
        or record["retained_bytes"] != len(payload)
        or response_artifacts[0].bytes != len(payload)
        or record["retained_sha256"] != content_hash(payload)
        or response_artifacts[0].sha256 != content_hash(payload)
        or record["complete_content_hash"] != trial.raw_response_hash
        or record["status"] != ("complete" if complete else "truncated")
        or (complete and record["complete_content_hash"] != content_hash(text))
    ):
        raise ValueError("retained response hashes, lengths or completeness disagree")
