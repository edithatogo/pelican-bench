"""Non-executing intake for the separate cycling-context experiment.

Receipts measure record integrity, never scene semantics or application control.
Frames and static views in a video bundle are observations of one creation attempt.
Reported Khronos and ffprobe results are bound to artifacts, not authenticated here.
"""

from __future__ import annotations

import json
import math
import re
import struct
from collections.abc import Mapping
from fractions import Fraction
from io import BytesIO
from operator import itemgetter
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from PIL import Image
from pydantic import ConfigDict, Field, field_validator, model_validator

from .io import content_hash
from .models import ArtifactRecord, StrictModel
from .scenes import (
    MAX_ARTIFACTS,
    MAX_BUNDLE_BYTES,
    MAX_FILE_BYTES,
    MAX_JSON_BYTES,
    Hash,
    SceneEvidence,
    SceneSubmission,
    ValidatorEvidence,
    ValidatorStatus,
    _bundle_file,
    _check_trajectory,
    _error_text,
    _inspect_glb,
    _json_object,
    _read_bounded,
    _relative_path,
    _verify_artifact_inventory,
)
from .svg import assert_safe_svg

EXPERIMENT_ID = "pelican-cycling-context/0.1"
MANIFEST_NAME = "cycling-submission.json"
STATIC_PROFILE_ID = "cycling-context-four-views/0.1"
VIDEO_PROFILE_ID = "cycling-context-video/0.1"
ScenarioId = Literal[
    "beach-footpath", "velodrome", "enduro-world-championships", "belgian-cobbled-classic"
]
MediaStage = Literal["static-2d", "static-3d", "video-3d"]
CyclingCondition = Literal[
    "svg-code",
    "penpot-app",
    "threejs-code",
    "blender-app",
    "threejs-video",
    "blender-app-video",
    "blender-bpy-reference",
    "blender-bpy-video-reference",
]
_CONDITIONS = {
    "static-2d": {"svg-code", "penpot-app"},
    "static-3d": {"threejs-code", "blender-app", "blender-bpy-reference"},
    "video-3d": {"threejs-video", "blender-app-video", "blender-bpy-video-reference"},
}
_APPLICATION_CONDITIONS = {"penpot-app", "blender-app", "blender-app-video"}
_DIAGNOSTIC_CONDITIONS = {"blender-bpy-reference", "blender-bpy-video-reference"}


def _path_tuple(value: Any) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)) or any(type(path) is not str for path in value):
        raise ValueError("paths must be an array of strings")
    return tuple(value)


class VideoSpec(StrictModel):
    """Fixed capture policy and ordered artifact roles, including partial failures."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    profile_id: Literal["cycling-context-video/0.1"] = VIDEO_PROFILE_ID
    fps: Literal[12] = 12
    duration_seconds: Literal[4] = 4
    frame_count: Literal[48] = 48
    width: Literal[512] = 512
    height: Literal[512] = 512
    animation_path: str | None = None
    validator_report_path: str | None = None
    frames: tuple[str, ...] = Field(default=(), max_length=48)
    movie_path: str | None = None
    ffprobe_report_path: str | None = None
    metadata_path: str | None = None

    @field_validator("frames", mode="before")
    @classmethod
    def strict_frames(cls, value: Any) -> tuple[str, ...]:
        return _path_tuple(value)

    def artifact_paths(self) -> tuple[str, ...]:
        return tuple(
            path
            for path in (
                self.animation_path,
                self.validator_report_path,
                *self.frames,
                self.movie_path,
                self.ffprobe_report_path,
                self.metadata_path,
            )
            if path is not None
        )


class FfprobeEvidence(StrictModel):
    """Movie-bound ffprobe output; a tool label is not proof of execution."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    schema_version: Literal["0.1.0"] = "0.1.0"
    tool: Literal["ffprobe"]
    tool_version: str = Field(min_length=1, max_length=1_024)
    movie_sha256: Hash
    returncode: int = 0
    report: dict[str, Any]

    @field_validator("tool_version")
    @classmethod
    def nonempty_version(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("ffprobe version must contain a non-whitespace character")
        return value


class CyclingSubmission(StrictModel):
    """One cycling creation attempt and all of its retained observations."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    schema_version: Literal["0.1.0"] = "0.1.0"
    experiment_id: Literal["pelican-cycling-context/0.1"] = EXPERIMENT_ID
    scenario_id: ScenarioId
    media_stage: MediaStage
    condition_id: CyclingCondition
    attempt_id: str = Field(min_length=1, max_length=256)
    attempt_status: Literal["success", "failed"]
    evidence_kind: SceneEvidence
    runtime: dict[str, str] = Field(min_length=4, max_length=64)
    native_path: str | None = None
    exchange_path: str | None = None
    preview_path: str | None = None
    view_paths: tuple[str, ...] = Field(default=(), max_length=4)
    render_metadata_path: str | None = None
    validator_report_path: str | None = None
    trajectory_path: str | None = None
    video: VideoSpec | None = None
    artifacts: tuple[ArtifactRecord, ...] = Field(default=(), max_length=MAX_ARTIFACTS)
    error: str | None = Field(default=None, min_length=1, max_length=4_000)

    @field_validator("attempt_id", "error")
    @classmethod
    def nonempty_text(cls, value: str | None) -> str | None:
        return SceneSubmission.nonempty_text(value)

    @field_validator("runtime")
    @classmethod
    def complete_runtime(cls, value: dict[str, str]) -> dict[str, str]:
        return SceneSubmission.complete_runtime(value)

    @field_validator("artifacts", mode="before")
    @classmethod
    def strict_artifacts(cls, value: Any) -> tuple[ArtifactRecord | dict[str, Any], ...]:
        return SceneSubmission.strict_artifacts(value)

    @field_validator("view_paths", mode="before")
    @classmethod
    def strict_views(cls, value: Any) -> tuple[str, ...]:
        return _path_tuple(value)

    def artifact_paths(self) -> tuple[str, ...]:
        return tuple(
            path
            for path in (
                self.native_path,
                self.exchange_path,
                self.preview_path,
                *self.view_paths,
                self.render_metadata_path,
                self.validator_report_path,
                self.trajectory_path,
                *(self.video.artifact_paths() if self.video else ()),
            )
            if path is not None
        )

    @model_validator(mode="after")
    def consistent_attempt(self) -> CyclingSubmission:
        if self.condition_id not in _CONDITIONS[self.media_stage]:
            raise ValueError("condition does not belong to the declared media stage")
        if (self.media_stage == "video-3d") != (self.video is not None):
            raise ValueError("only video-3d attempts require the fixed video specification")
        if self.evidence_kind == "model-attempt":
            if {"model_id", "model_revision"} - self.runtime.keys():
                raise ValueError("model attempts require model_id and model_revision in runtime")
            if self.condition_id in _DIAGNOSTIC_CONDITIONS:
                raise ValueError("Blender Python producers are reference-fixture evidence only")
        if self.condition_id in _APPLICATION_CONDITIONS:
            if self.runtime["control_method"] != "structured-tools":
                raise ValueError("application conditions require structured-tools control")
            if self.attempt_status == "success" and self.trajectory_path is None:
                raise ValueError("application success requires an action/observation trajectory")
        records = {artifact.path: artifact for artifact in self.artifacts}
        if len(self.artifacts) != len({path.casefold() for path in records}):
            raise ValueError("artifact paths must be unique, including case variants")
        for path in records:
            _relative_path(path)
        if (
            any(item.bytes > MAX_FILE_BYTES for item in self.artifacts)
            or sum(item.bytes for item in self.artifacts) > MAX_BUNDLE_BYTES
        ):
            raise ValueError("declared artifact sizes exceed the intake budget")
        roles = list(self.artifact_paths())
        if (
            self.condition_id == "svg-code"
            and self.native_path is not None
            and self.native_path == self.exchange_path
        ):
            roles.remove(self.native_path)
        if len(roles) != len(set(roles)):
            raise ValueError("artifact roles must be distinct except direct SVG source/export")
        for path in roles:
            _relative_path(path)
            if path not in records:
                raise ValueError(f"required artifact is absent from the manifest: {path}")
        if self.native_path is not None:
            if self.condition_id == "svg-code":
                suffixes = {".svg"}
            elif self.condition_id == "penpot-app":
                suffixes = {".penpot", ".zip"}
            elif self.condition_id.startswith("threejs-"):
                suffixes = {".js", ".mjs"}
            else:
                suffixes = {".blend"}
            if PurePosixPath(self.native_path).suffix not in suffixes:
                raise ValueError("native extension does not match the experimental condition")
        svg = self.media_stage == "static-2d"
        typed_roles = [
            (
                self.exchange_path,
                ".svg" if svg else ".glb",
                "image/svg+xml" if svg else "model/gltf-binary",
            )
        ]
        typed_roles.extend((path, ".png", "image/png") for path in self.view_paths)
        typed_roles.append((self.preview_path, ".png", "image/png"))
        if self.video:
            typed_roles.extend((path, ".png", "image/png") for path in self.video.frames)
            typed_roles.extend(
                (
                    (self.video.animation_path, ".glb", "model/gltf-binary"),
                    (self.video.movie_path, ".mp4", "video/mp4"),
                )
            )
        for path, suffix, media_type in typed_roles:
            if path is not None and (
                PurePosixPath(path).suffix != suffix or records[path].media_type != media_type
            ):
                raise ValueError(
                    f"artifact extension or media type does not match its role: {path}"
                )
        if self.attempt_status == "failed":
            if self.error is None:
                raise ValueError("failed attempts require an error and remain in the record")
            return self
        if self.error is not None or self.native_path is None or self.exchange_path is None:
            raise ValueError("successful attempts require native/export artifacts and no error")
        if svg:
            if (
                self.preview_path is None
                or self.view_paths
                or self.validator_report_path
                or self.render_metadata_path
            ):
                raise ValueError("static-2d success requires one preview, without 3D view roles")
        elif (
            len(self.view_paths) != 4
            or self.validator_report_path is None
            or self.render_metadata_path is None
        ):
            raise ValueError("3D success requires four views, render metadata and a Khronos report")
        if self.video and (
            len(self.video.frames) != self.video.frame_count
            or any(
                path is None
                for path in (
                    self.video.animation_path,
                    self.video.validator_report_path,
                    self.video.movie_path,
                    self.video.ffprobe_report_path,
                    self.video.metadata_path,
                )
            )
        ):
            raise ValueError("video success requires animation, 48 frames, movie and bound reports")
        return self


class CyclingReceipt(StrictModel):
    """Integrity result with failure status and strict limits on evidence claims."""

    schema_version: Literal["0.1.0"] = "0.1.0"
    experiment_id: Literal["pelican-cycling-context/0.1"] = EXPERIMENT_ID
    receipt_id: str
    submission_hash: Hash | None
    runtime_hash: Hash | None
    artifact_manifest_hash: Hash | None
    scenario_id: ScenarioId | None
    media_stage: MediaStage | None
    condition_id: CyclingCondition | None
    attempt_id: str | None
    attempt_status: Literal["success", "failed", "unreadable"]
    evidence_kind: SceneEvidence | None
    attempt_error: str | None
    valid: bool = Field(
        description="Attempt-record and bundle integrity only; a failed attempt can be valid."
    )
    diagnostics: dict[str, int | str] = Field(default_factory=dict)
    validator_report_status: ValidatorStatus
    animation_validator_report_status: ValidatorStatus
    ffprobe_report_status: ValidatorStatus
    report_authenticity_verified: Literal[False] = False
    semantic_quality_assessed: Literal[False] = False
    application_qualified: Literal[False] = False
    empirical_claim_permitted: Literal[False] = False
    evidence_level: Literal["E0", "E2"]
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


def _inspect_png(raw: bytes) -> None:
    if (
        len(raw) < 24
        or raw[:8] != b"\x89PNG\r\n\x1a\n"
        or raw[12:16] != b"IHDR"
        or struct.unpack_from(">II", raw, 16) != (512, 512)
    ):
        raise ValueError("capture must be a 512 by 512 PNG")
    with Image.open(BytesIO(raw), formats=["PNG"]) as image:
        if image.size != (512, 512):
            raise ValueError("capture must be a 512 by 512 PNG")
        image.load()


def _inspect_animation(raw: bytes) -> dict[str, int | str]:
    diagnostics = _inspect_glb(raw)
    length = struct.unpack_from("<I", raw, 12)[0]
    document = _json_object(raw[20 : 20 + length])
    animations = document.get("animations")
    if (
        not isinstance(animations, list)
        or len(animations) != 1
        or not isinstance(animations[0], dict)
    ):
        raise ValueError("animation GLB requires one bounded transform clip")
    channels = animations[0].get("channels")
    samplers = animations[0].get("samplers")
    if (
        not isinstance(channels, list)
        or not 1 <= len(channels) <= 1_000
        or not isinstance(samplers, list)
        or not 1 <= len(samplers) <= 1_000
    ):
        raise ValueError("animation clip requires bounded channels and samplers")
    for channel in channels:
        if (
            not isinstance(channel, dict)
            or type(channel.get("sampler")) is not int
            or not 0 <= channel["sampler"] < len(samplers)
            or not isinstance(channel.get("target"), dict)
            or channel["target"].get("path") not in ("translation", "rotation", "scale")
            or type(channel["target"].get("node")) is not int
            or not 0 <= channel["target"]["node"] < len(document.get("nodes", []))
        ):
            raise ValueError("animation channels must target existing node transforms")
    return diagnostics


def _capture_header(metadata: dict[str, Any], evidence_kind: SceneEvidence) -> None:
    if (
        metadata.get("schema_version") != "0.1.0"
        or metadata.get("evidence_kind") != evidence_kind
        or metadata.get("empirical_claim_permitted") is not False
        or metadata.get("application_control_qualified") is not False
        or type(metadata.get("scene_loads")) is not int
        or metadata["scene_loads"] != 1
        or type(metadata.get("submitted_source_executions")) is not int
        or metadata["submitted_source_executions"] != 0
    ):
        raise ValueError("capture metadata must retain evidence scope and one frozen scene load")


def _camera_profile(profile: Any, *, video: bool) -> None:
    if (
        not isinstance(profile, dict)
        or profile.get("id") != (VIDEO_PROFILE_ID if video else STATIC_PROFILE_ID)
        or any(
            type(profile.get(key)) not in (int, float) or profile[key] != expected
            for key, expected in (
                ("width", 512),
                ("height", 512),
                ("elevation_degrees", 30),
                ("half_span", 6),
            )
        )
        or profile.get("projection") != "orthographic"
        or profile.get("bounds_normalization") is not False
        or profile.get("animation") is not video
        or profile.get("target") != [0, 1.3, 0]
        or any(type(value) not in (int, float) for value in profile.get("target", []))
        or profile.get("azimuth_degrees") != (45 if video else [45, 135, 225, 315])
        or (video and profile.get("camera_motion") is not False)
    ):
        raise ValueError("capture metadata changed the fixed camera or normalization profile")


def _static_metadata(
    raw: bytes, submission: CyclingSubmission, records: dict[str, ArtifactRecord]
) -> None:
    metadata = _json_object(raw)
    _capture_header(metadata, submission.evidence_kind)
    _camera_profile(metadata.get("profile"), video=False)
    views = metadata.get("views")
    assert submission.exchange_path  # nosec B101
    if (
        metadata.get("scene_sha256") != records[submission.exchange_path].sha256
        or not isinstance(views, list)
        or len(views) != 4
    ):
        raise ValueError("static metadata must bind the scene and four views")
    for path, angle, view in zip(submission.view_paths, (45, 135, 225, 315), views, strict=True):
        if (
            not isinstance(view, dict)
            or view.get("path") != path
            or view.get("sha256") != records[path].sha256
            or type(view.get("bytes")) is not int
            or view["bytes"] != records[path].bytes
            or view.get("azimuth_degrees") != angle
            or view.get("elevation_degrees") != 30
        ):
            raise ValueError("static metadata must bind ordered views at the four fixed angles")


def _khronos_status(raw: bytes, scene_hash: str | None) -> ValidatorStatus:
    evidence = ValidatorEvidence.model_validate(_json_object(raw))
    if scene_hash is None or evidence.scene_sha256 != scene_hash:
        raise ValueError("Khronos report does not bind the declared GLB")
    errors = evidence.report["issues"]["numErrors"]
    return "reported-fail" if errors else "reported-pass"


def _reported_number(value: Any) -> Fraction:
    # ffprobe uses integers, decimals and ratios. Exponents let short strings
    # trigger arbitrarily large powers of ten inside Fraction before comparison.
    if (
        type(value) not in (str, int)
        or len(str(value)) > 64
        or (
            isinstance(value, str)
            and re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+|/[0-9]+)?", value) is None
        )
    ):
        raise ValueError("ffprobe numerical fields must be bounded integers, decimals or ratios")
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("ffprobe numerical field is invalid") from exc


def _probe_stream(evidence: FfprobeEvidence, video: VideoSpec) -> dict[str, Any]:
    streams = evidence.report.get("streams")
    container = evidence.report.get("format")
    if (
        evidence.returncode != 0
        or evidence.report.get("error") is not None
        or not isinstance(streams, list)
        or len(streams) != 1
        or not isinstance(streams[0], dict)
        or not isinstance(container, dict)
    ):
        raise ValueError("ffprobe must report one video stream and a successful probe")
    stream = streams[0]
    if (
        stream.get("codec_type") != "video"
        or not isinstance(stream.get("codec_name"), str)
        or not stream["codec_name"].strip()
        or type(stream.get("width")) is not int
        or stream["width"] != video.width
        or type(stream.get("height")) is not int
        or stream["height"] != video.height
        or _reported_number(stream.get("nb_read_frames")) != video.frame_count
        or _reported_number(stream.get("avg_frame_rate")) != video.fps
        or _reported_number(stream.get("r_frame_rate")) != video.fps
        or _reported_number(stream.get("duration")) != video.duration_seconds
        or _reported_number(container.get("duration")) != video.duration_seconds
    ):
        raise ValueError("ffprobe output does not match the fixed 48-frame video profile")
    return stream


def _video_metadata(
    raw: bytes,
    submission: CyclingSubmission,
    records: dict[str, ArtifactRecord],
    codec: str,
) -> None:
    video = submission.video
    assert video is not None  # nosec B101
    metadata = _json_object(raw)
    _capture_header(metadata, submission.evidence_kind)
    profile = metadata.get("profile")
    _camera_profile(profile, video=True)
    frames = metadata.get("frames")
    movie = metadata.get("video")
    if (
        not isinstance(profile, dict)
        or profile.get("id") != video.profile_id
        or any(
            type(profile.get(key)) is not int or profile[key] != getattr(video, key)
            for key in ("fps", "duration_seconds", "frame_count", "width", "height")
        )
        or not isinstance(frames, list)
        or len(frames) != video.frame_count
        or not isinstance(movie, dict)
    ):
        raise ValueError("video metadata does not match the declared capture profile")
    assert video.animation_path and video.movie_path and submission.exchange_path  # nosec B101
    if (
        metadata.get("scene_sha256") != records[video.animation_path].sha256
        or metadata.get("static_scene_sha256") != records[submission.exchange_path].sha256
        or movie.get("path") != video.movie_path
        or movie.get("sha256") != records[video.movie_path].sha256
        or type(movie.get("bytes")) is not int
        or movie["bytes"] != records[video.movie_path].bytes
        or movie.get("codec") != codec
    ):
        raise ValueError("video metadata does not bind the declared scenes and movie")
    times = profile.get("sample_times")
    if not isinstance(times, list) or len(times) != video.frame_count:
        raise ValueError("video metadata must declare all 48 fixed sample times")
    for index, path in enumerate(video.frames):
        frame = frames[index]
        if not isinstance(frame, dict):
            raise ValueError("frame metadata must contain objects")
        frame_time = frame.get("time_seconds")
        if (
            type(frame.get("index")) is not int
            or frame["index"] != index
            or frame.get("path") != path
            or frame.get("sha256") != records[path].sha256
            or type(frame.get("bytes")) is not int
            or frame["bytes"] != records[path].bytes
            or frame.get("azimuth_degrees") != 45
            or frame.get("elevation_degrees") != 30
            or not isinstance(frame.get("camera_matrix_world"), list)
            or len(frame["camera_matrix_world"]) != 16
            or any(type(value) not in (int, float) for value in frame["camera_matrix_world"])
            or frame["camera_matrix_world"] != frames[0].get("camera_matrix_world")
            or type(frame_time) not in (int, float)
            or type(times[index]) not in (int, float)
            or not math.isclose(frame_time, index / video.fps, rel_tol=0, abs_tol=1e-9)
            or not math.isclose(times[index], index / video.fps, rel_tol=0, abs_tol=1e-9)
        ):
            raise ValueError("frame metadata must bind ordered artifacts at times i/12")


def verify_cycling_bundle(bundle_root: str | Path, manifest: str = MANIFEST_NAME) -> CyclingReceipt:
    """Verify immutable attempt evidence without executing submitted source or video."""
    root = Path(bundle_root)
    submission: CyclingSubmission | None = None
    submission_hash = runtime_hash = artifact_manifest_hash = None
    errors: list[str] = []
    warnings = [
        "Diagnostic intake only; native applications, scene semantics and physical motion were not assessed.",
        "Khronos and ffprobe reports are artifact-bound observations with unverified execution authenticity.",
    ]
    statuses: dict[str, ValidatorStatus] = {
        "validator_report_status": "not-provided",
        "animation_validator_report_status": "not-provided",
        "ffprobe_report_status": "not-provided",
    }
    diagnostics: dict[str, int | str] = {}
    try:
        if root.is_symlink() or not root.is_dir():
            raise ValueError("bundle root must be a directory and not a symlink")
        raw_manifest = _read_bounded(_bundle_file(root, manifest), MAX_JSON_BYTES)
        submission_hash = content_hash(raw_manifest)
        submission = CyclingSubmission.model_validate(_json_object(raw_manifest))
        video = submission.video
        report_roles = (
            ("validator_report_status", submission.validator_report_path, submission.exchange_path),
            (
                "animation_validator_report_status",
                video.validator_report_path if video else None,
                video.animation_path if video else None,
            ),
        )
        for key, report_path, _ in report_roles:
            if report_path:
                statuses[key] = "not-checked"
        if video and video.ffprobe_report_path:
            statuses["ffprobe_report_status"] = "not-checked"
        inventory = sorted(
            (artifact.model_dump() for artifact in submission.artifacts), key=itemgetter("path")
        )
        artifact_manifest_hash = content_hash(inventory)
        runtime_hash = content_hash(
            {
                "experiment_id": submission.experiment_id,
                "scenario_id": submission.scenario_id,
                "media_stage": submission.media_stage,
                "condition_id": submission.condition_id,
                "runtime": submission.runtime,
                "video_profile": video.model_dump(
                    include={
                        "profile_id",
                        "fps",
                        "duration_seconds",
                        "frame_count",
                        "width",
                        "height",
                    }
                )
                if video
                else None,
            }
        )
        submission_hash = content_hash(
            {**submission.model_dump(mode="json"), "artifacts": inventory}
        )
        retained = _verify_artifact_inventory(
            root, manifest, submission.artifacts, set(submission.artifact_paths())
        )
        records = {artifact.path: artifact for artifact in submission.artifacts}
        successful = submission.attempt_status == "success"
        if successful:
            assert submission.native_path and submission.exchange_path  # nosec B101
            native = retained[submission.native_path]
            if submission.condition_id.startswith("threejs-"):
                if not native.decode("utf-8").strip():
                    raise ValueError("native JavaScript source is empty")
            elif submission.condition_id.startswith("blender-"):
                if len(native) < 12 or not native.startswith(b"BLENDER"):
                    raise ValueError("native Blender file header is invalid")
            elif not native:
                raise ValueError("native artifact is empty")
            if submission.media_stage == "static-2d":
                assert_safe_svg(retained[submission.exchange_path].decode("utf-8"))
            else:
                diagnostics.update(_inspect_glb(retained[submission.exchange_path]))
                assert submission.render_metadata_path  # nosec B101
                _static_metadata(retained[submission.render_metadata_path], submission, records)
            for path in (submission.preview_path, *submission.view_paths):
                if path is not None:
                    _inspect_png(retained[path])
            if video:
                assert video.animation_path  # nosec B101
                animated = _inspect_animation(retained[video.animation_path])
                diagnostics["animation_glb_bytes"] = len(retained[video.animation_path])
                diagnostics["animation_meshes"] = animated["meshes"]
                for path in video.frames:
                    _inspect_png(retained[path])
                diagnostics.update(
                    {
                        "video_profile": video.profile_id,
                        "frame_count": video.frame_count,
                        "fps": video.fps,
                        "duration_seconds": video.duration_seconds,
                    }
                )
        if submission.trajectory_path:
            _check_trajectory(retained[submission.trajectory_path], submission.evidence_kind)
        for key, report_path, scene_path in report_roles:
            if report_path:
                statuses[key] = "invalid"
                statuses[key] = _khronos_status(
                    retained[report_path],
                    records[scene_path].sha256 if scene_path else None,
                )
                if successful and statuses[key] == "reported-fail":
                    raise ValueError("Khronos report contains format errors")
        codec = ""
        if video and video.ffprobe_report_path:
            statuses["ffprobe_report_status"] = "invalid"
            evidence = FfprobeEvidence.model_validate(
                _json_object(retained[video.ffprobe_report_path])
            )
            if (
                video.movie_path is None
                or evidence.movie_sha256 != records[video.movie_path].sha256
            ):
                raise ValueError("ffprobe report does not bind the declared movie")
            try:
                codec = _probe_stream(evidence, video)["codec_name"]
            except ValueError as exc:
                statuses["ffprobe_report_status"] = "reported-fail"
                if successful:
                    raise
                warnings.append(f"Failed attempt retains ffprobe profile failure: {exc}")
            else:
                statuses["ffprobe_report_status"] = "reported-pass"
        if video and successful:
            assert video.metadata_path  # nosec B101
            _video_metadata(retained[video.metadata_path], submission, records, codec)
        if not successful:
            warnings.append(
                "Failed attempt retained; incomplete captures and native content were not promoted to success."
            )
    except (OSError, ValueError, TypeError, KeyError, RecursionError, struct.error) as exc:
        errors.append(_error_text(exc))
    payload = {
        "submission_hash": submission_hash,
        "runtime_hash": runtime_hash,
        "artifact_manifest_hash": artifact_manifest_hash,
        "scenario_id": submission.scenario_id if submission else None,
        "media_stage": submission.media_stage if submission else None,
        "condition_id": submission.condition_id if submission else None,
        "attempt_id": submission.attempt_id if submission else None,
        "attempt_status": submission.attempt_status if submission else "unreadable",
        "evidence_kind": submission.evidence_kind if submission else None,
        "attempt_error": submission.error if submission else None,
        "valid": bool(submission and not errors),
        "diagnostics": diagnostics,
        **statuses,
        "evidence_level": "E0" if errors else "E2",
        "errors": tuple(errors),
        "warnings": tuple(warnings),
    }
    return CyclingReceipt.model_validate(
        {"receipt_id": "cycling-receipt:" + content_hash(payload).split(":", 1)[1][:24], **payload}
    )


def record_cycling_bundle(bundle_root: str | Path, submission: Mapping[str, Any]) -> CyclingReceipt:
    """Seal one new attempt; the caller supplies declaration fields, not an inventory.

    Invalid declarations and existing manifests raise ValueError/OSError before
    replacement. A truthful failed attempt may be sealed and return valid=True.
    """
    root = Path(bundle_root)
    manifest_path = root / MANIFEST_NAME
    if root.is_symlink() or not root.is_dir():
        raise ValueError("bundle root must be a directory and not a symlink")
    if manifest_path.exists() or manifest_path.is_symlink():
        raise ValueError("bundle already has a manifest; retain it and use a new attempt")
    if "artifacts" in submission:
        raise ValueError("artifact inventory is computed from the bundle")
    records: list[ArtifactRecord] = []
    total = 0
    media_types = {
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".glb": "model/gltf-binary",
        ".blend": "application/x-blender",
        ".mjs": "text/javascript",
        ".js": "text/javascript",
        ".mp4": "video/mp4",
        ".json": "application/json",
        ".txt": "text/plain",
    }
    for index, path in enumerate(root.rglob("*")):
        if index >= MAX_ARTIFACTS * 2 or path.is_symlink():
            raise ValueError("bundle exceeds its entry budget or contains a symlink")
        if path.is_dir():
            continue
        raw = _read_bounded(path, MAX_FILE_BYTES)
        total += len(raw)
        if total > MAX_BUNDLE_BYTES or len(records) >= MAX_ARTIFACTS:
            raise ValueError("bundle exceeds its artifact count or byte budget")
        records.append(
            ArtifactRecord(
                path=path.relative_to(root).as_posix(),
                media_type=media_types.get(path.suffix, "application/octet-stream"),
                sha256=content_hash(raw),
                bytes=len(raw),
            )
        )
    value = CyclingSubmission.model_validate(
        {**submission, "artifacts": tuple(sorted(records, key=lambda item: item.path))}
    )
    with manifest_path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(value.model_dump(mode="json"), indent=2, sort_keys=True) + "\n")
    return verify_cycling_bundle(root)
