from __future__ import annotations

import json
import shutil
import struct
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from pelicanbench import cycling
from pelicanbench.cycling import (
    CyclingSubmission,
    record_cycling_bundle,
    verify_cycling_bundle,
)
from pelicanbench.io import file_hash
from pelicanbench.scenes import verify_scene_bundle


def _glb(*, animated: bool = False, external: bool = False) -> bytes:
    document: dict[str, Any] = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "buffers": [{"byteLength": 36}],
        "bufferViews": [{"buffer": 0, "byteLength": 36}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"}],
    }
    if animated:
        document["animations"] = [
            {
                "samplers": [{"input": 0, "output": 0}],
                "channels": [{"sampler": 0, "target": {"node": 0, "path": "translation"}}],
            }
        ]
    if external:
        document["buffers"][0]["uri"] = "https://invalid.test/external.bin"
    encoded = json.dumps(document, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 4)
    chunks = struct.pack("<II", len(encoded), 0x4E4F534A) + encoded
    chunks += struct.pack("<II", 36, 0x004E4942) + bytes(36)
    return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


def _png(size: tuple[int, int] = (512, 512)) -> bytes:
    output = BytesIO()
    Image.new("RGB", size, (20, 100, 180)).save(output, format="PNG")
    return output.getvalue()


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value), encoding="utf-8")


def _record(path: Path, root: Path) -> dict[str, Any]:
    return {
        "path": path.relative_to(root).as_posix(),
        "sha256": file_hash(path),
        "bytes": path.stat().st_size,
    }


def _profile(*, video: bool = False) -> dict[str, Any]:
    value: dict[str, Any] = {
        "id": cycling.VIDEO_PROFILE_ID if video else cycling.STATIC_PROFILE_ID,
        "width": 512,
        "height": 512,
        "elevation_degrees": 30,
        "projection": "orthographic",
        "half_span": 6,
        "target": [0, 1.3, 0],
        "bounds_normalization": False,
        "animation": video,
        "azimuth_degrees": 45 if video else [45, 135, 225, 315],
    }
    if video:
        value.update(
            {
                "camera_motion": False,
                "fps": 12,
                "duration_seconds": 4,
                "frame_count": 48,
                "sample_times": [index / 12 for index in range(48)],
            }
        )
    return value


def _header() -> dict[str, Any]:
    return {
        "schema_version": "0.1.0",
        "evidence_kind": "reference-fixture",
        "empirical_claim_permitted": False,
        "application_control_qualified": False,
        "scene_loads": 1,
        "submitted_source_executions": 0,
    }


def _khronos(root: Path, scene: str, report: str) -> None:
    # Synthetic reports exercise bindings. They are not real conformance evidence.
    _write_json(
        root / report,
        {
            "schema_version": "0.1.0",
            "validator": "KhronosGroup/glTF-Validator",
            "validator_version": "synthetic-test",
            "scene_sha256": file_hash(root / scene),
            "report": {
                "validatorVersion": "synthetic-test",
                "issues": {"numErrors": 0, "numWarnings": 0, "numInfos": 0, "numHints": 0},
            },
        },
    )


def _bundle(tmp_path: Path, *, condition: str = "threejs-video") -> tuple[Path, dict[str, Any]]:
    root = tmp_path / "bundle"
    root.mkdir()
    pixels = _png()
    stage = (
        "static-2d"
        if condition in {"svg-code", "penpot-app"}
        else "video-3d"
        if "video" in condition
        else "static-3d"
    )
    application = condition in {"penpot-app", "blender-app", "blender-app-video"}
    value: dict[str, Any] = {
        "scenario_id": "beach-footpath",
        "media_stage": stage,
        "condition_id": condition,
        "attempt_id": "reference-test",
        "attempt_status": "success",
        "evidence_kind": "reference-fixture",
        "runtime": {
            "application": "test",
            "application_version": "synthetic-test",
            "control_method": "structured-tools" if application else "trusted-reference-code",
            "capture_method": "synthetic-test",
        },
    }
    if application:
        _write_json(
            root / "trajectory.json",
            {
                "schema_version": "0.1.0",
                "evidence_kind": "reference-fixture",
                "events": [
                    {
                        "index": 0,
                        "timestamp": "2026-12-15T00:00:00Z",
                        "action": {"type": "synthetic-inspection"},
                        "state_hash": "sha256:" + "0" * 64,
                    }
                ],
            },
        )
        value["trajectory_path"] = "trajectory.json"
    if stage == "static-2d":
        (root / "scene.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><circle cx="256" cy="256" r="80"/></svg>'
        )
        (root / "preview.png").write_bytes(pixels)
        native = "scene.svg" if condition == "svg-code" else "scene.penpot"
        if native != "scene.svg":
            (root / native).write_bytes(b"PK synthetic native document")
        value.update(
            {"native_path": native, "exchange_path": "scene.svg", "preview_path": "preview.png"}
        )
        return root, value
    native = "scene.mjs" if condition.startswith("threejs-") else "scene.blend"
    (root / native).write_bytes(
        b"export function scene() {}"
        if native.endswith(".mjs")
        else b"BLENDER-v310 synthetic native"
    )
    (root / "scene.glb").write_bytes(_glb())
    _khronos(root, "scene.glb", "validator-report.json")
    views = []
    for angle in (45, 135, 225, 315):
        path = root / f"view-{angle:03d}.png"
        path.write_bytes(pixels)
        views.append({**_record(path, root), "azimuth_degrees": angle, "elevation_degrees": 30})
    _write_json(
        root / "render-metadata.json",
        {
            **_header(),
            "profile": _profile(),
            "scene_sha256": file_hash(root / "scene.glb"),
            "views": views,
        },
    )
    value.update(
        {
            "native_path": native,
            "exchange_path": "scene.glb",
            "view_paths": [view["path"] for view in views],
            "render_metadata_path": "render-metadata.json",
            "validator_report_path": "validator-report.json",
        }
    )
    if stage == "static-3d":
        return root, value
    (root / "animation.glb").write_bytes(_glb(animated=True))
    _khronos(root, "animation.glb", "animation-validator-report.json")
    frames = []
    (root / "frames").mkdir()
    for index in range(48):
        path = root / "frames" / f"frame-{index:04d}.png"
        path.write_bytes(pixels)
        frames.append(
            {
                **_record(path, root),
                "index": index,
                "time_seconds": index / 12,
                "azimuth_degrees": 45,
                "elevation_degrees": 30,
                "camera_matrix_world": [float(item) for item in range(16)],
            }
        )
    # Intentionally not a genuine movie: an intake pass cannot authenticate ffprobe.
    (root / "video.mp4").write_bytes(b"synthetic movie bytes for report-binding tests")
    _write_json(
        root / "ffprobe-report.json",
        {
            "schema_version": "0.1.0",
            "tool": "ffprobe",
            "tool_version": "synthetic-test",
            "returncode": 0,
            "movie_sha256": file_hash(root / "video.mp4"),
            "report": {
                "streams": [
                    {
                        "codec_type": "video",
                        "codec_name": "h264",
                        "width": 512,
                        "height": 512,
                        "nb_read_frames": "48",
                        "avg_frame_rate": "12/1",
                        "r_frame_rate": "12/1",
                        "duration": "4.000000",
                    }
                ],
                "format": {"duration": "4.000000"},
            },
        },
    )
    _write_json(
        root / "video-metadata.json",
        {
            **_header(),
            "profile": _profile(video=True),
            "scene_sha256": file_hash(root / "animation.glb"),
            "static_scene_sha256": file_hash(root / "scene.glb"),
            "frames": frames,
            "video": {**_record(root / "video.mp4", root), "codec": "h264"},
        },
    )
    value["video"] = {
        "animation_path": "animation.glb",
        "validator_report_path": "animation-validator-report.json",
        "frames": [frame["path"] for frame in frames],
        "movie_path": "video.mp4",
        "ffprobe_report_path": "ffprobe-report.json",
        "metadata_path": "video-metadata.json",
    }
    return root, value


def _manifest(root: Path) -> dict[str, Any]:
    return json.loads((root / cycling.MANIFEST_NAME).read_text())


def _refresh(root: Path, value: dict[str, Any] | None = None) -> None:
    value = _manifest(root) if value is None else value
    for record in value["artifacts"]:
        path = root / record["path"]
        if path.is_file():
            record.update(sha256=file_hash(path), bytes=path.stat().st_size)
    _write_json(root / cycling.MANIFEST_NAME, value)


@pytest.mark.parametrize(
    "condition",
    [
        "svg-code",
        "penpot-app",
        "threejs-code",
        "blender-app",
        "blender-bpy-reference",
        "threejs-video",
        "blender-app-video",
        "blender-bpy-video-reference",
    ],
)
def test_all_routes_preserve_diagnostic_scope(tmp_path: Path, condition: str) -> None:
    root, value = _bundle(tmp_path, condition=condition)
    receipt = record_cycling_bundle(root, value)
    assert receipt.valid, receipt.errors
    assert receipt.attempt_status == "success" and receipt.condition_id == condition
    assert receipt.experiment_id == "pelican-cycling-context/0.1"
    assert receipt.scenario_id == "beach-footpath"
    assert receipt.evidence_level == "E2"
    assert not receipt.semantic_quality_assessed
    assert not receipt.report_authenticity_verified
    assert not receipt.application_qualified and not receipt.empirical_claim_permitted
    assert verify_cycling_bundle(root) == receipt
    if receipt.media_stage == "video-3d":
        assert receipt.diagnostics["frame_count"] == 48
        assert receipt.ffprobe_report_status == "reported-pass"
        assert receipt.animation_validator_report_status == "reported-pass"


def test_receipt_binds_scenario_runtime_and_ordered_sequence(tmp_path: Path) -> None:
    root, value = _bundle(tmp_path)
    original = record_cycling_bundle(root, value)
    copy = tmp_path / "copy"
    shutil.copytree(root, copy)
    assert verify_cycling_bundle(copy) == original
    saved = _manifest(root)
    saved["artifacts"].reverse()
    _write_json(root / cycling.MANIFEST_NAME, saved)
    assert verify_cycling_bundle(root) == original
    saved["scenario_id"] = "velodrome"
    _refresh(root, saved)
    changed = verify_cycling_bundle(root)
    assert changed.valid and changed.runtime_hash != original.runtime_hash
    assert changed.receipt_id != original.receipt_id
    assert changed.artifact_manifest_hash == original.artifact_manifest_hash
    saved["runtime"]["application_version"] = "another-version"
    _refresh(root, saved)
    assert verify_cycling_bundle(root).runtime_hash != changed.runtime_hash
    saved["video"]["frames"].reverse()
    _refresh(root, saved)
    assert not verify_cycling_bundle(root).valid


@pytest.mark.parametrize("failure", ["tamper", "unlisted", "missing", "symlink", "root-symlink"])
def test_bundle_inventory_fails_closed(tmp_path: Path, failure: str) -> None:
    root, value = _bundle(tmp_path, condition="svg-code")
    record_cycling_bundle(root, value)
    if failure == "tamper":
        (root / "preview.png").write_bytes(b"changed")
    elif failure == "unlisted":
        (root / "extra.txt").write_text("unlisted")
    elif failure == "missing":
        (root / "preview.png").unlink()
    elif failure == "symlink":
        outside = tmp_path / "outside.png"
        shutil.move(root / "preview.png", outside)
        (root / "preview.png").symlink_to(outside)
    else:
        alias = tmp_path / "alias"
        alias.symlink_to(root, target_is_directory=True)
        root = alias
    assert not verify_cycling_bundle(root).valid


@pytest.mark.parametrize(
    "path",
    [
        "../outside.svg",
        "file:///outside.svg",
        "/outside.svg",
        "a\\b.svg",
        "a/../scene.svg",
        "./scene.svg",
        "a//scene.svg",
    ],
)
def test_selected_paths_cannot_escape(tmp_path: Path, path: str) -> None:
    root, value = _bundle(tmp_path, condition="svg-code")
    record_cycling_bundle(root, value)
    saved = _manifest(root)
    saved["native_path"] = path
    _write_json(root / cycling.MANIFEST_NAME, saved)
    assert not verify_cycling_bundle(root).valid


@pytest.mark.parametrize(
    "failure",
    [
        "wrong-stage",
        "unknown-scenario",
        "extra-claim",
        "diagnostic-model",
        "model-without-revision",
        "application-source",
        "no-trajectory",
        "native-extension",
        "duplicate-artifact",
        "case-alias",
        "coerced-bytes",
        "excess-bytes",
        "wrong-media",
        "duplicate-role",
        "blank-runtime",
        "blank-attempt",
        "no-error",
        "success-error",
        "bad-fps",
        "missing-video",
        "missing-frames",
        "missing-probe",
        "bad-view-array",
        "unnecessary-video",
    ],
)
def test_declarations_do_not_coerce_scope_or_claim_success(tmp_path: Path, failure: str) -> None:
    root, value = _bundle(tmp_path, condition="blender-bpy-video-reference")
    record_cycling_bundle(root, value)
    saved = _manifest(root)
    if failure == "wrong-stage":
        saved["media_stage"] = "static-2d"
    elif failure == "unknown-scenario":
        saved["scenario_id"] = "road-race"
    elif failure == "extra-claim":
        saved["evidence_level"] = "E3"
    elif failure in {"diagnostic-model", "model-without-revision"}:
        saved["evidence_kind"] = "model-attempt"
        if failure == "diagnostic-model":
            saved["runtime"].update(model_id="test", model_revision="test-revision")
    elif failure in {"application-source", "no-trajectory"}:
        saved["condition_id"] = "blender-app-video"
        if failure == "no-trajectory":
            saved["runtime"]["control_method"] = "structured-tools"
    elif failure == "native-extension":
        saved["native_path"] = "scene.glb"
    elif failure in {"duplicate-artifact", "case-alias"}:
        duplicate = dict(saved["artifacts"][0])
        if failure == "case-alias":
            duplicate["path"] = duplicate["path"].upper()
        saved["artifacts"].append(duplicate)
    elif failure == "coerced-bytes":
        saved["artifacts"][0]["bytes"] = True
    elif failure == "excess-bytes":
        saved["artifacts"][0]["bytes"] = cycling.MAX_FILE_BYTES + 1
    elif failure == "wrong-media":
        next(item for item in saved["artifacts"] if item["path"] == "video.mp4")["media_type"] = (
            "application/octet-stream"
        )
    elif failure == "duplicate-role":
        saved["video"]["movie_path"] = saved["native_path"]
    elif failure == "blank-runtime":
        saved["runtime"]["capture_method"] = " "
    elif failure == "blank-attempt":
        saved["attempt_id"] = " "
    elif failure == "no-error":
        saved["attempt_status"] = "failed"
    elif failure == "success-error":
        saved["error"] = "cannot be successful"
    elif failure == "bad-fps":
        saved["video"]["fps"] = 24
    elif failure == "missing-video":
        saved["video"] = None
    elif failure == "missing-frames":
        saved["video"]["frames"].pop()
    elif failure == "missing-probe":
        saved["video"]["ffprobe_report_path"] = None
    elif failure == "bad-view-array":
        saved["view_paths"] = "view-045.png"
    else:
        saved.update(condition_id="blender-bpy-reference", media_stage="static-3d")
    _write_json(root / cycling.MANIFEST_NAME, saved)
    assert not verify_cycling_bundle(root).valid


@pytest.mark.parametrize(
    "report_name", ["validator-report.json", "animation-validator-report.json"]
)
def test_reported_glb_failure_remains_a_valid_failed_record(
    tmp_path: Path, report_name: str
) -> None:
    root, value = _bundle(tmp_path)
    record_cycling_bundle(root, value)
    report = json.loads((root / report_name).read_text())
    report["report"]["issues"]["numErrors"] = 1
    _write_json(root / report_name, report)
    _refresh(root)
    assert not verify_cycling_bundle(root).valid
    saved = _manifest(root)
    saved.update(attempt_status="failed", error="Validator reported a format error")
    _refresh(root, saved)
    receipt = verify_cycling_bundle(root)
    assert receipt.valid and receipt.attempt_status == "failed"
    status = (
        receipt.validator_report_status
        if report_name.startswith("validator")
        else receipt.animation_validator_report_status
    )
    assert status == "reported-fail"
    assert receipt.attempt_error == "Validator reported a format error"
    report["scene_sha256"] = "sha256:" + "0" * 64
    _write_json(root / report_name, report)
    _refresh(root)
    assert not verify_cycling_bundle(root).valid


@pytest.mark.parametrize(
    "failure",
    [
        "returncode",
        "wrong-count",
        "wrong-fps",
        "zero-denominator",
        "wrong-duration",
        "wrong-dimensions",
        "extra-stream",
        "missing-stream",
        "bad-version",
        "unbound",
        "coerced-width",
    ],
)
def test_probe_must_bind_movie_and_fixed_profile(tmp_path: Path, failure: str) -> None:
    root, value = _bundle(tmp_path)
    record_cycling_bundle(root, value)
    report = json.loads((root / "ffprobe-report.json").read_text())
    stream = report["report"]["streams"][0]
    if failure == "returncode":
        report["returncode"] = 1
    elif failure == "wrong-count":
        stream["nb_read_frames"] = "47"
    elif failure in {"wrong-fps", "zero-denominator"}:
        stream["avg_frame_rate"] = "24/1" if failure == "wrong-fps" else "12/0"
    elif failure == "wrong-duration":
        report["report"]["format"]["duration"] = "3.99"
    elif failure in {"wrong-dimensions", "coerced-width"}:
        stream["width"] = 256 if failure == "wrong-dimensions" else "512"
    elif failure == "extra-stream":
        report["report"]["streams"].append({"codec_type": "audio"})
    elif failure == "missing-stream":
        report["report"]["streams"] = []
    elif failure == "bad-version":
        report["tool_version"] = " "
    else:
        report["movie_sha256"] = "sha256:" + "0" * 64
    _write_json(root / "ffprobe-report.json", report)
    _refresh(root)
    assert not verify_cycling_bundle(root).valid


@pytest.mark.parametrize("reported", [48, "48", "48.0", "48/1", "+48"])
def test_probe_accepts_bounded_native_number_forms(tmp_path: Path, reported: int | str) -> None:
    root, value = _bundle(tmp_path)
    record_cycling_bundle(root, value)
    report = json.loads((root / "ffprobe-report.json").read_text())
    report["report"]["streams"][0]["nb_read_frames"] = reported
    _write_json(root / "ffprobe-report.json", report)
    _refresh(root)
    receipt = verify_cycling_bundle(root)
    assert receipt.valid, receipt.errors
    assert receipt.ffprobe_report_status == "reported-pass"


@pytest.mark.parametrize(
    "reported",
    ["1e1000000000", "1e-1000000000", "48e0", "4_8", " 48 ", "0" * 65],
)
def test_probe_rejects_unbounded_numbers_before_fraction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reported: str
) -> None:
    root, value = _bundle(tmp_path)
    record_cycling_bundle(root, value)
    report = json.loads((root / "ffprobe-report.json").read_text())
    report["report"]["streams"][0]["nb_read_frames"] = reported
    _write_json(root / "ffprobe-report.json", report)
    _refresh(root)

    def unexpected_fraction(_value: object) -> None:
        pytest.fail("untrusted numerical syntax reached Fraction before validation")

    monkeypatch.setattr(cycling, "Fraction", unexpected_fraction)
    receipt = verify_cycling_bundle(root)
    assert not receipt.valid
    assert receipt.ffprobe_report_status == "reported-fail"
    assert "ffprobe numerical fields must be bounded" in receipt.errors[0]


def test_failed_probe_and_incomplete_sequence_stay_in_denominator(tmp_path: Path) -> None:
    root = tmp_path / "failed"
    root.mkdir()
    (root / "video.mp4").write_bytes(b"incomplete movie")
    _write_json(
        root / "ffprobe-report.json",
        {
            "tool": "ffprobe",
            "tool_version": "synthetic-test",
            "returncode": 1,
            "movie_sha256": file_hash(root / "video.mp4"),
            "report": {"error": {"string": "invalid input"}},
        },
    )
    value = {
        "scenario_id": "velodrome",
        "media_stage": "video-3d",
        "condition_id": "threejs-video",
        "attempt_id": "failed-attempt",
        "attempt_status": "failed",
        "evidence_kind": "reference-fixture",
        "runtime": {
            "application": "test",
            "application_version": "test",
            "control_method": "trusted-reference-code",
            "capture_method": "failed",
        },
        "error": "Encoder failed",
        "video": {"movie_path": "video.mp4", "ffprobe_report_path": "ffprobe-report.json"},
    }
    receipt = record_cycling_bundle(root, value)
    assert receipt.valid and receipt.attempt_status == "failed"
    assert receipt.ffprobe_report_status == "reported-fail"
    assert receipt.attempt_error == "Encoder failed"
    assert receipt.diagnostics == {}


@pytest.mark.parametrize("metadata_name", ["render-metadata.json", "video-metadata.json"])
@pytest.mark.parametrize(
    "failure",
    [
        "projection",
        "normalization",
        "target",
        "azimuth",
        "elevation",
        "scope",
        "loads",
        "scene-hash",
        "view-hash",
    ],
)
def test_capture_metadata_rejects_profile_or_binding_drift(
    tmp_path: Path, metadata_name: str, failure: str
) -> None:
    root, value = _bundle(tmp_path)
    record_cycling_bundle(root, value)
    metadata = json.loads((root / metadata_name).read_text())
    if failure == "projection":
        metadata["profile"]["projection"] = "perspective"
    elif failure == "normalization":
        metadata["profile"]["bounds_normalization"] = True
    elif failure == "target":
        metadata["profile"]["target"] = [0, 2, 0]
    elif failure == "azimuth":
        metadata["profile"]["azimuth_degrees"] = 90
    elif failure == "elevation":
        metadata["profile"]["elevation_degrees"] = 20
    elif failure == "scope":
        metadata["application_control_qualified"] = True
    elif failure == "loads":
        metadata["scene_loads"] = True
    elif failure == "scene-hash":
        metadata["scene_sha256"] = "sha256:" + "0" * 64
    else:
        key = "views" if metadata_name.startswith("render") else "frames"
        metadata[key][0]["sha256"] = "sha256:" + "0" * 64
    _write_json(root / metadata_name, metadata)
    _refresh(root)
    assert not verify_cycling_bundle(root).valid


@pytest.mark.parametrize(
    "failure",
    [
        "fps",
        "duration",
        "sample-time",
        "frame-time",
        "frame-order",
        "frame-count",
        "matrix",
        "camera-motion",
        "movie-hash",
        "movie-codec",
        "coerced-index",
    ],
)
def test_video_metadata_binds_exact_sequence(tmp_path: Path, failure: str) -> None:
    root, value = _bundle(tmp_path)
    record_cycling_bundle(root, value)
    metadata = json.loads((root / "video-metadata.json").read_text())
    if failure in {"fps", "duration"}:
        metadata["profile"]["fps" if failure == "fps" else "duration_seconds"] = 24
    elif failure == "sample-time":
        metadata["profile"]["sample_times"][-1] = 4
    elif failure == "frame-time":
        metadata["frames"][0]["time_seconds"] = 1 / 12
    elif failure == "frame-order":
        metadata["frames"].reverse()
    elif failure == "frame-count":
        metadata["frames"].pop()
    elif failure == "matrix":
        metadata["frames"][1]["camera_matrix_world"][12] += 1
    elif failure == "camera-motion":
        metadata["profile"]["camera_motion"] = True
    elif failure in {"movie-hash", "movie-codec"}:
        metadata["video"]["sha256" if failure == "movie-hash" else "codec"] = "changed"
    else:
        metadata["frames"][0]["index"] = False
    _write_json(root / "video-metadata.json", metadata)
    _refresh(root)
    assert not verify_cycling_bundle(root).valid


@pytest.mark.parametrize(
    "failure",
    [
        "static-animation",
        "external-glb",
        "truncated-glb",
        "bad-png-size",
        "corrupt-png",
        "empty-native",
    ],
)
def test_success_requires_bounded_parseable_role_artifacts(tmp_path: Path, failure: str) -> None:
    root, value = _bundle(tmp_path)
    if failure == "static-animation":
        (root / "animation.glb").write_bytes(_glb())
    elif failure in {"external-glb", "truncated-glb"}:
        (root / "scene.glb").write_bytes(
            _glb(external=True) if failure == "external-glb" else b"glTF"
        )
    elif failure == "bad-png-size":
        (root / "frames/frame-0000.png").write_bytes(_png((256, 256)))
    elif failure == "corrupt-png":
        (root / "frames/frame-0000.png").write_bytes(_png()[:24])
    else:
        (root / "scene.mjs").write_text(" ")
    receipt = record_cycling_bundle(root, value)
    assert not receipt.valid and receipt.attempt_status == "success"


def test_svg_security_and_preview_dimensions_are_enforced(tmp_path: Path) -> None:
    root, value = _bundle(tmp_path, condition="svg-code")
    (root / "scene.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    )
    assert not record_cycling_bundle(root, value).valid
    (root / cycling.MANIFEST_NAME).unlink()
    (root / "scene.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"><circle r="10"/></svg>'
    )
    (root / "preview.png").write_bytes(_png((800, 600)))
    assert not record_cycling_bundle(root, value).valid


def test_sealing_is_exclusive_bounded_and_rejects_symlinks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, value = _bundle(tmp_path, condition="svg-code")
    (root / "linked").symlink_to(root / "scene.svg")
    with pytest.raises(ValueError, match="symlink"):
        record_cycling_bundle(root, value)
    (root / "linked").unlink()
    with pytest.raises(ValueError, match="inventory"):
        record_cycling_bundle(root, {**value, "artifacts": []})
    monkeypatch.setattr(cycling, "MAX_BUNDLE_BYTES", 1)
    with pytest.raises(ValueError, match="byte budget"):
        record_cycling_bundle(root, value)
    monkeypatch.undo()
    record_cycling_bundle(root, value)
    before = (root / cycling.MANIFEST_NAME).read_bytes()
    with pytest.raises(ValueError, match="already has a manifest"):
        record_cycling_bundle(root, value)
    assert (root / cycling.MANIFEST_NAME).read_bytes() == before


def test_unreadable_or_duplicate_json_retains_invalid_receipt(tmp_path: Path) -> None:
    missing = verify_cycling_bundle(tmp_path / "absent")
    assert not missing.valid and missing.attempt_status == "unreadable"
    root = tmp_path / "bundle"
    root.mkdir()
    (root / cycling.MANIFEST_NAME).write_text('{"experiment_id":"x","experiment_id":"y"}')
    receipt = verify_cycling_bundle(root)
    assert not receipt.valid and receipt.submission_hash
    assert "duplicate JSON key" in receipt.errors[0]


def test_legacy_scene_receipt_identities_survive_shared_inventory_refactor(
    tmp_path: Path, root: Path
) -> None:
    # This is the trusted, checked-in archive, not a submitted ZIP.
    with zipfile.ZipFile(
        root / "benchmark/evidence/advisory/t21/four-stage-reference-20261215.zip"
    ) as archive:
        archive.extractall(tmp_path)
    bundle_root = tmp_path / "pelican-four-stage-reference-20261215"
    receipts = json.loads(
        (root / "benchmark/evidence/advisory/t21/reference-pilot.json").read_text()
    )["receipts"]
    for stored in receipts:
        producer, _, variant = stored["attempt_id"].partition("-")
        observed = verify_scene_bundle(bundle_root / producer / variant)
        assert observed.model_dump(mode="json") == stored


def test_model_runtime_can_be_retained_without_empirical_promotion(tmp_path: Path) -> None:
    root, value = _bundle(tmp_path, condition="svg-code")
    value["evidence_kind"] = "model-attempt"
    value["runtime"].update(model_id="test-model", model_revision="immutable-test-revision")
    receipt = record_cycling_bundle(root, value)
    assert receipt.valid and receipt.evidence_kind == "model-attempt"
    assert not receipt.empirical_claim_permitted
    assert CyclingSubmission.model_validate(_manifest(root)).scenario_id == "beach-footpath"
