"""Bounded, non-executing intake for the experimental static 3D scene bundles.

``valid`` means the attempt record and its declared bundle passed integrity checks.
A coherent failed attempt can be valid; its attempt_status still records failure.
Validity is not permission to execute source, full glTF validation, semantic scoring,
or empirical qualification. Khronos reports are separate, artifact-bound evidence;
their authenticity is not established here.
"""

from __future__ import annotations

import json
import math
import stat
import struct
from operator import itemgetter
from pathlib import Path, PurePosixPath
from typing import Annotated, Any, Literal, cast

from pydantic import ConfigDict, Field, ValidationError, field_validator, model_validator

from .io import content_hash
from .models import ArtifactRecord, StrictModel, TrajectoryEvent

EXPERIMENT_ID = "pelican-four-stage/0.1"
MAX_ARTIFACTS = 128
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_BUNDLE_BYTES = 128 * 1024 * 1024
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_JSON_NODES = 100_000
MAX_TRAJECTORY_EVENTS = 1_000

SceneCondition = Literal["threejs-code", "blender-app", "blender-bpy-reference"]
SceneEvidence = Literal["reference-fixture", "model-attempt"]
ValidatorStatus = Literal[
    "not-provided", "not-checked", "reported-pass", "reported-fail", "invalid"
]
Hash = Annotated[str, Field(pattern=r"^sha256:[0-9a-f]{64}$")]


def _relative_path(value: str) -> PurePosixPath:
    path = PurePosixPath(value)
    if (
        not value
        or len(value) > 512
        or any(ord(character) < 32 for character in value)
        or "\\" in value
        or ":" in value
        or path.is_absolute()
        or ".." in path.parts
        or path.as_posix() != value
        or value == "."
    ):
        raise ValueError(f"not a canonical bundle-relative path: {value!r}")
    return path


class SceneSubmission(StrictModel):
    """Experimental attempt and complete file inventory, independent of frozen V1."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    schema_version: Literal["0.1.0"] = "0.1.0"
    experiment_id: Literal["pelican-four-stage/0.1"] = EXPERIMENT_ID
    condition_id: SceneCondition
    attempt_id: str = Field(min_length=1, max_length=256)
    attempt_status: Literal["success", "failed"]
    evidence_kind: SceneEvidence
    runtime: dict[str, str] = Field(min_length=4, max_length=64)
    native_path: str | None = None
    exchange_path: str | None = None
    trajectory_path: str | None = None
    validator_report_path: str | None = None
    artifacts: tuple[ArtifactRecord, ...] = Field(default=(), max_length=MAX_ARTIFACTS)
    error: str | None = Field(default=None, min_length=1, max_length=4_000)

    @field_validator("attempt_id", "error")
    @classmethod
    def nonempty_text(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("text must contain a non-whitespace character")
        return value

    @field_validator("runtime")
    @classmethod
    def complete_runtime(cls, value: dict[str, str]) -> dict[str, str]:
        required = {"application", "application_version", "control_method", "capture_method"}
        if required - value.keys():
            raise ValueError("runtime is missing: " + ", ".join(sorted(required - value.keys())))
        if any(
            not key.strip() or not item.strip() or len(key) > 128 or len(item) > 1_024
            for key, item in value.items()
        ):
            raise ValueError("runtime keys and values must be bounded nonempty strings")
        return value

    @field_validator("artifacts", mode="before")
    @classmethod
    def strict_artifacts(cls, value: Any) -> tuple[ArtifactRecord | dict[str, Any], ...]:
        if not isinstance(value, (list, tuple)):
            raise ValueError("artifacts must be an array")
        values: list[ArtifactRecord | dict[str, Any]] = []
        for item in value:
            if isinstance(item, ArtifactRecord):
                values.append(item)
            elif isinstance(item, dict):
                record = cast("dict[str, Any]", item)
                if type(record.get("bytes")) is not int or any(
                    type(record.get(key)) is not str for key in ("path", "media_type", "sha256")
                ):
                    raise ValueError(
                        "artifact bytes must be an integer and identifiers must be strings"
                    )
                values.append(record)
            else:
                raise ValueError("each artifact must be an object")
        return tuple(values)

    @model_validator(mode="after")
    def consistent_attempt(self) -> SceneSubmission:
        paths = [artifact.path for artifact in self.artifacts]
        if len(paths) != len({path.casefold() for path in paths}):
            raise ValueError("artifact paths must be unique, including case variants")
        for path in paths:
            _relative_path(path)
        if (
            any(artifact.bytes > MAX_FILE_BYTES for artifact in self.artifacts)
            or sum(artifact.bytes for artifact in self.artifacts) > MAX_BUNDLE_BYTES
        ):
            raise ValueError("declared artifact sizes exceed the intake budget")
        roles = (
            self.native_path,
            self.exchange_path,
            self.trajectory_path,
            self.validator_report_path,
        )
        selected = [path for path in roles if path is not None]
        if len(selected) != len(set(selected)):
            raise ValueError("native, exchange, trajectory and validator files must be distinct")
        for path in selected:
            _relative_path(path)
            if path not in paths:
                raise ValueError(f"required artifact is absent from the manifest: {path}")
        if self.native_path is not None:
            allowed = {".js", ".mjs"} if self.condition_id == "threejs-code" else {".blend"}
            if PurePosixPath(self.native_path).suffix not in allowed:
                raise ValueError("native extension does not match the experimental condition")
        if self.exchange_path is not None:
            exchange = next(item for item in self.artifacts if item.path == self.exchange_path)
            if (
                PurePosixPath(self.exchange_path).suffix != ".glb"
                or exchange.media_type != "model/gltf-binary"
            ):
                raise ValueError(
                    "exchange artifact must be a .glb with model/gltf-binary media type"
                )
        if self.attempt_status == "success":
            if self.native_path is None or self.exchange_path is None or self.error is not None:
                raise ValueError("successful attempts require native and GLB files and no error")
            if self.condition_id == "blender-app" and self.trajectory_path is None:
                raise ValueError(
                    "Blender application attempts require an action/observation trajectory"
                )
        elif self.error is None:
            raise ValueError("failed attempts require an error and remain in the record")
        if (
            self.condition_id == "blender-bpy-reference"
            and self.evidence_kind != "reference-fixture"
        ):
            raise ValueError("the bpy reference producer is reference-fixture evidence only")
        if (
            self.condition_id == "blender-app"
            and self.runtime["control_method"] != "structured-tools"
        ):
            raise ValueError(
                "blender-app requires structured-tools control in this experimental version"
            )
        if (
            self.evidence_kind == "model-attempt"
            and {"model_id", "model_revision"} - self.runtime.keys()
        ):
            raise ValueError("model attempts require model_id and model_revision in runtime")
        return self


class ValidatorEvidence(StrictModel):
    """A retained Khronos report; its name is not proof of an authenticated run."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    schema_version: Literal["0.1.0"] = "0.1.0"
    validator: Literal["KhronosGroup/glTF-Validator"]
    validator_version: str = Field(min_length=1, max_length=128)
    scene_sha256: Hash
    report: dict[str, Any]

    @model_validator(mode="after")
    def consistent_report(self) -> ValidatorEvidence:
        if (
            not self.validator_version.strip()
            or self.report.get("validatorVersion") != self.validator_version
        ):
            raise ValueError("validator version does not match the standard report")
        issues = self.report.get("issues")
        if not isinstance(issues, dict) or any(
            type(issues.get(key)) is not int or issues[key] < 0
            for key in ("numErrors", "numWarnings", "numInfos", "numHints")
        ):
            raise ValueError("validator issue counts must be nonnegative integers")
        return self


class SceneReceipt(StrictModel):
    """Integrity result; attempt_status independently records success or failure."""

    schema_version: Literal["0.1.0"] = "0.1.0"
    experiment_id: Literal["pelican-four-stage/0.1"] = EXPERIMENT_ID
    receipt_id: str
    submission_hash: Hash | None
    runtime_hash: Hash | None
    artifact_manifest_hash: Hash | None
    condition_id: SceneCondition | None
    attempt_id: str | None
    attempt_status: Literal["success", "failed", "unreadable"]
    evidence_kind: SceneEvidence | None
    attempt_error: str | None
    valid: bool = Field(
        description="Attempt-record and bundle integrity only; a failed attempt can be valid."
    )
    glb_diagnostics: dict[str, int | str] = Field(default_factory=dict)
    validator_report_status: ValidatorStatus
    validator_authenticity_verified: Literal[False] = False
    evidence_level: Literal["E0", "E2"]
    empirical_claim_permitted: Literal[False] = False
    application_qualified: Literal[False] = False
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _json_object(raw: bytes) -> dict[str, Any]:
    if len(raw) > MAX_JSON_BYTES:
        raise ValueError("JSON exceeds the intake byte budget")
    value: Any = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    if not isinstance(value, dict):
        raise ValueError("JSON document must be an object")
    pending: list[tuple[Any, int]] = [(value, 0)]
    visited = 0
    while pending:
        item, depth = pending.pop()
        visited += 1
        if depth > 64 or visited > MAX_JSON_NODES:
            raise ValueError("JSON exceeds the nesting or node budget")
        if isinstance(item, dict):
            pending.extend((child, depth + 1) for child in item.values())
        elif isinstance(item, list):
            pending.extend((child, depth + 1) for child in item)
        elif isinstance(item, float) and not math.isfinite(item):
            raise ValueError("nonfinite JSON numbers are forbidden")
    return cast("dict[str, Any]", value)


def _read_bounded(path: Path, limit: int) -> bytes:
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode):
        raise ValueError("symlink files are forbidden")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("artifact is not a regular file")
    if info.st_size > limit:
        raise ValueError("file exceeds the intake byte budget")
    with path.open("rb") as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit or len(raw) != info.st_size:
        raise ValueError("file size changed or exceeded the intake byte budget")
    return raw


def _bundle_file(root: Path, value: str) -> Path:
    path = root
    for part in _relative_path(value).parts:
        path /= part
        if path.is_symlink():
            raise ValueError("symlink paths are forbidden")
    return path


def load_scene_submission(path: str | Path) -> SceneSubmission:
    """Load a bounded manifest. Use verify_scene_bundle for file/evidence checks."""
    return SceneSubmission.model_validate(_json_object(_read_bounded(Path(path), MAX_JSON_BYTES)))


def _inspect_glb(raw: bytes) -> dict[str, int | str]:
    # This checks container/resource bounds, not glTF conformance. The normative
    # format checker is KhronosGroup/glTF-Validator, retained as separate evidence.
    if len(raw) < 20:
        raise ValueError("GLB header or first chunk is truncated")
    magic, version, size = struct.unpack_from("<4sII", raw)
    if magic != b"glTF" or version != 2 or size != len(raw):
        raise ValueError("GLB magic, version or declared file length is invalid")
    chunks: list[tuple[int, bytes]] = []
    offset = 12
    while offset < size:
        if offset + 8 > size:
            raise ValueError("GLB chunk header is truncated")
        length, kind = struct.unpack_from("<II", raw, offset)
        offset += 8
        if length % 4 or offset + length > size:
            raise ValueError("GLB chunk alignment or length is invalid")
        chunks.append((kind, raw[offset : offset + length]))
        offset += length
        if len(chunks) > 2:
            raise ValueError("this GLB profile accepts only JSON and optional BIN chunks")
    if (
        not chunks
        or chunks[0][0] != 0x4E4F534A
        or (len(chunks) == 2 and chunks[1][0] != 0x004E4942)
    ):
        raise ValueError("GLB must contain JSON followed by an optional BIN chunk")
    document = _json_object(chunks[0][1])
    asset = document.get("asset")
    if not isinstance(asset, dict) or asset.get("version") != "2.0":
        raise ValueError("GLB JSON asset.version must be 2.0")
    pending: list[Any] = [document]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            if "uri" in item:
                raise ValueError("URI resources are forbidden; use embedded GLB buffers/images")
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    binary = chunks[1][1] if len(chunks) == 2 else b""
    buffers = document.get("buffers", [])
    if not isinstance(buffers, list) or len(buffers) > 1:
        raise ValueError("this GLB profile allows at most one embedded buffer")
    buffer_length = 0
    if buffers:
        buffer = buffers[0]
        if not isinstance(buffer, dict) or type(buffer.get("byteLength")) is not int:
            raise ValueError("embedded buffer byteLength must be an integer")
        buffer_length = buffer["byteLength"]
        if (
            buffer_length <= 0
            or not 0 <= len(binary) - buffer_length <= 3
            or any(binary[buffer_length:])
        ):
            raise ValueError("embedded buffer length or BIN padding is invalid")
    elif binary:
        raise ValueError("BIN data has no declared embedded buffer")
    views = document.get("bufferViews", [])
    images = document.get("images", [])
    if not isinstance(views, list) or not isinstance(images, list):
        raise ValueError("bufferViews and images must be arrays")
    for view in views:
        if not isinstance(view, dict):
            raise ValueError("bufferView must be an object")
        index, start, length = view.get("buffer"), view.get("byteOffset", 0), view.get("byteLength")
        if (
            type(index) is not int
            or index != 0
            or type(start) is not int
            or type(length) is not int
            or start < 0
            or length < 1
            or start + length > buffer_length
        ):
            raise ValueError("bufferView falls outside the embedded buffer")
    for image in images:
        if (
            not isinstance(image, dict)
            or type(image.get("bufferView")) is not int
            or not 0 <= image["bufferView"] < len(views)
        ):
            raise ValueError("embedded image must reference an existing bufferView")
    counts: dict[str, int | str] = {
        "profile": "embedded-glb/0.1",
        "json_bytes": len(chunks[0][1]),
        "binary_bytes": len(binary),
    }
    for field in ("nodes", "meshes", "materials", "scenes"):
        entries = document.get(field, [])
        if not isinstance(entries, list):
            raise ValueError(f"GLB {field} must be an array")
        counts[field] = len(entries)
    return counts


def _check_trajectory(raw: bytes, expected_kind: SceneEvidence) -> None:
    value = _json_object(raw)
    if (
        set(value) != {"schema_version", "evidence_kind", "events"}
        or value["schema_version"] != "0.1.0"
        or value["evidence_kind"] != expected_kind
    ):
        raise ValueError(
            "trajectory must preserve the evidence kind and cannot assert qualification"
        )
    events = value["events"]
    if not isinstance(events, list) or not 1 <= len(events) <= MAX_TRAJECTORY_EVENTS:
        raise ValueError("trajectory requires a bounded nonempty event array")
    for index, value in enumerate(events):
        event = TrajectoryEvent.model_validate(value)
        if event.index != index:
            raise ValueError("trajectory indices must be consecutive from zero")


def _error_text(error: Exception) -> str:
    if isinstance(error, ValidationError):
        return "; ".join(
            f"{'.'.join(map(str, item['loc']))}: {item['msg']}"
            for item in error.errors(include_input=False, include_url=False)[:8]
        )
    return f"{type(error).__name__}: {error}"[:2_000]


def _verify_artifact_inventory(
    root: Path,
    manifest: str,
    artifacts: tuple[ArtifactRecord, ...],
    selected: set[str | None],
) -> dict[str, bytes]:
    """Check complete bounded inventories for both experimental bundle contracts."""
    found: set[str] = set()
    for index, path in enumerate(root.rglob("*")):
        if index >= MAX_ARTIFACTS * 2:
            raise ValueError("bundle exceeds the directory-entry budget")
        if path.is_symlink():
            raise ValueError("symlink entries are forbidden")
        if path.is_file():
            found.add(path.relative_to(root).as_posix())
        elif not path.is_dir():
            raise ValueError("bundle contains a nonregular filesystem entry")
    expected = {item.path for item in artifacts}
    if manifest in expected:
        raise ValueError("the submission manifest cannot list itself as an artifact")
    if found != expected | {manifest}:
        raise ValueError(
            f"bundle coverage mismatch; unlisted={sorted(found - expected - {manifest})[:8]}, missing={sorted(expected - found)[:8]}"
        )
    retained: dict[str, bytes] = {}
    total = 0
    for artifact in artifacts:
        raw = _read_bounded(_bundle_file(root, artifact.path), MAX_FILE_BYTES)
        total += len(raw)
        if total > MAX_BUNDLE_BYTES:
            raise ValueError("bundle exceeds the total byte budget")
        if len(raw) != artifact.bytes or content_hash(raw) != artifact.sha256:
            raise ValueError(f"artifact size or hash mismatch: {artifact.path}")
        if artifact.path in selected:
            retained[artifact.path] = raw
    return retained


def verify_scene_bundle(
    bundle_root: str | Path, manifest: str = "scene-submission.json"
) -> SceneReceipt:
    """Inspect an immutable bundle without executing code or opening a native app.

    Receipts belong outside the bundle. Every contained file except the submission
    manifest must be declared. A coherent failed attempt can return valid=True while
    retaining attempt_status='failed', its error and any available artifacts.
    """
    root = Path(bundle_root)
    submission: SceneSubmission | None = None
    submission_hash: str | None = None
    runtime_hash: str | None = None
    artifact_manifest_hash: str | None = None
    errors: list[str] = []
    warnings = [
        "Diagnostic intake only; native code was not executed and semantic quality was not assessed."
    ]
    diagnostics: dict[str, int | str] = {}
    report_status: ValidatorStatus = "not-provided"
    try:
        if root.is_symlink() or not root.is_dir():
            raise ValueError("bundle root must be a directory and not a symlink")
        raw_manifest = _read_bounded(_bundle_file(root, manifest), MAX_JSON_BYTES)
        submission_hash = content_hash(raw_manifest)
        submission = SceneSubmission.model_validate(_json_object(raw_manifest))
        report_status = "not-checked" if submission.validator_report_path else "not-provided"
        inventory = sorted(
            (artifact.model_dump() for artifact in submission.artifacts), key=itemgetter("path")
        )
        artifact_manifest_hash = content_hash(inventory)
        runtime_hash = content_hash(
            {
                "experiment_id": submission.experiment_id,
                "condition_id": submission.condition_id,
                "runtime": submission.runtime,
            }
        )
        submission_hash = content_hash(
            {**submission.model_dump(mode="json"), "artifacts": inventory}
        )
        selected = {
            submission.native_path,
            submission.exchange_path,
            submission.trajectory_path,
            submission.validator_report_path,
        }
        retained = _verify_artifact_inventory(root, manifest, submission.artifacts, selected)
        if submission.attempt_status == "success":
            assert submission.native_path is not None and submission.exchange_path is not None  # nosec B101
            native = retained[submission.native_path]
            if submission.condition_id == "threejs-code":
                if not native.decode("utf-8").strip():
                    raise ValueError("native JavaScript source is empty")
            elif len(native) < 12 or not native.startswith(b"BLENDER"):
                raise ValueError("native Blender file header is invalid")
            diagnostics = _inspect_glb(retained[submission.exchange_path])
        if submission.trajectory_path is not None:
            _check_trajectory(retained[submission.trajectory_path], submission.evidence_kind)
        if submission.validator_report_path is not None:
            report_status = "invalid"
            evidence = ValidatorEvidence.model_validate(
                _json_object(retained[submission.validator_report_path])
            )
            if submission.exchange_path is None or evidence.scene_sha256 != content_hash(
                retained[submission.exchange_path]
            ):
                raise ValueError("Khronos report does not bind the submitted GLB")
            issue_count = evidence.report["issues"]["numErrors"]
            report_status = "reported-fail" if issue_count else "reported-pass"
            if issue_count and submission.attempt_status == "success":
                raise ValueError(f"Khronos report contains {issue_count} format errors")
            if issue_count:
                warnings.append(
                    f"Failed attempt retains {issue_count} reported glTF format errors."
                )
            warnings.append(
                "Khronos report is artifact-bound; execution authenticity is unverified."
            )
        else:
            warnings.append(
                "No Khronos validator report was provided; full glTF format validation is outstanding."
            )
    except (OSError, ValueError, TypeError, KeyError, RecursionError, struct.error) as exc:
        errors.append(_error_text(exc))
    payload = {
        "submission_hash": submission_hash,
        "runtime_hash": runtime_hash,
        "artifact_manifest_hash": artifact_manifest_hash,
        "condition_id": submission.condition_id if submission else None,
        "attempt_id": submission.attempt_id if submission else None,
        "attempt_status": submission.attempt_status if submission else "unreadable",
        "evidence_kind": submission.evidence_kind if submission else None,
        "attempt_error": submission.error if submission else None,
        "valid": bool(submission and not errors),
        "glb_diagnostics": diagnostics,
        "validator_report_status": report_status,
        "evidence_level": "E0" if errors else "E2",
        "errors": tuple(errors),
        "warnings": tuple(warnings),
    }
    return SceneReceipt.model_validate(
        {
            "receipt_id": "scene-receipt:" + content_hash(payload).split(":", 1)[1][:24],
            **payload,
        }
    )
