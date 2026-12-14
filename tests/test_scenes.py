from __future__ import annotations

import json
import shutil
import struct
from pathlib import Path
from typing import Any

import pytest

from pelicanbench import scenes
from pelicanbench.io import file_hash
from pelicanbench.models import ArtifactRecord
from pelicanbench.scenes import SceneSubmission, load_scene_submission, verify_scene_bundle


def _glb(document: dict[str, Any] | None = None, binary: bytes = bytes(36)) -> bytes:
    value = document or {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [{"buffer": 0, "byteLength": len(binary)}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"}],
    }
    encoded = json.dumps(value, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 4)
    binary += bytes(-len(binary) % 4)
    chunks = struct.pack("<II", len(encoded), 0x4E4F534A) + encoded
    if binary:
        chunks += struct.pack("<II", len(binary), 0x004E4942) + binary
    return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


def _save(root: Path, value: dict[str, Any], *, refresh: bool = True) -> None:
    if refresh:
        value["artifacts"] = [
            {
                "path": path.relative_to(root).as_posix(),
                "media_type": "model/gltf-binary"
                if path.suffix == ".glb"
                else "application/octet-stream",
                "sha256": file_hash(path),
                "bytes": path.stat().st_size,
            }
            for path in sorted(root.rglob("*"))
            if path.is_file() and path.name != "scene-submission.json"
        ]
    (root / "scene-submission.json").write_text(json.dumps(value), encoding="utf-8")


def _bundle(tmp_path: Path, *, validator: bool = True) -> tuple[Path, dict[str, Any]]:
    root = tmp_path / "bundle"
    root.mkdir()
    (root / "scene.mjs").write_text("export function buildScene() {}\n", encoding="utf-8")
    (root / "scene.glb").write_bytes(_glb())
    value: dict[str, Any] = {
        "schema_version": "0.1.0",
        "experiment_id": "pelican-four-stage/0.1",
        "condition_id": "threejs-code",
        "attempt_id": "reference-initial",
        "attempt_status": "success",
        "evidence_kind": "reference-fixture",
        "runtime": {
            "application": "three.js",
            "application_version": "test",
            "control_method": "reference-constructor",
            "capture_method": "fixed-four-view",
        },
        "native_path": "scene.mjs",
        "exchange_path": "scene.glb",
        "artifacts": [],
    }
    if validator:
        # A deliberately synthetic report tests intake binding, never execution authenticity.
        report = {
            "schema_version": "0.1.0",
            "validator": "KhronosGroup/glTF-Validator",
            "validator_version": "test",
            "scene_sha256": file_hash(root / "scene.glb"),
            "report": {
                "validatorVersion": "test",
                "issues": {"numErrors": 0, "numWarnings": 0, "numInfos": 0, "numHints": 0},
            },
        }
        (root / "validator-report.json").write_text(json.dumps(report), encoding="utf-8")
        value["validator_report_path"] = "validator-report.json"
    _save(root, value)
    return root, value


def test_scene_receipt_binds_runtime_artifacts_and_retains_fixture_scope(tmp_path: Path) -> None:
    root, value = _bundle(tmp_path)
    first = verify_scene_bundle(root)
    assert first.valid and first.attempt_status == "success"
    assert first.evidence_kind == "reference-fixture" and first.evidence_level == "E2"
    assert first.validator_report_status == "reported-pass"
    assert not first.validator_authenticity_verified
    assert not first.application_qualified and not first.empirical_claim_permitted
    assert first == verify_scene_bundle(root)
    copy = tmp_path / "copied"
    shutil.copytree(root, copy)
    assert first == verify_scene_bundle(copy)

    value["artifacts"].reverse()
    _save(root, value, refresh=False)
    assert first == verify_scene_bundle(root)

    value["runtime"]["application_version"] = "changed"
    _save(root, value)
    changed = verify_scene_bundle(root)
    assert changed.valid
    assert changed.runtime_hash != first.runtime_hash
    assert changed.submission_hash != first.submission_hash
    assert changed.receipt_id != first.receipt_id
    assert changed.artifact_manifest_hash == first.artifact_manifest_hash


def test_scene_tampering_and_manifest_coverage_fail(tmp_path: Path) -> None:
    root, value = _bundle(tmp_path)
    (root / "scene.mjs").write_text("export function otherScene() {}\n", encoding="utf-8")
    tampered = verify_scene_bundle(root)
    assert not tampered.valid and tampered.validator_report_status == "not-checked"
    _save(root, value)
    (root / "unlisted.txt").write_text("not committed", encoding="utf-8")
    assert any("unlisted" in error for error in verify_scene_bundle(root).errors)
    (root / "unlisted.txt").unlink()
    (root / "scene.mjs").unlink()
    assert not verify_scene_bundle(root).valid


@pytest.mark.parametrize(
    "path",
    [
        "../outside.mjs",
        "/outside.mjs",
        "file:///x.mjs",
        "a\\b.mjs",
        "a/../b.mjs",
        "./scene.mjs",
        "a//b.mjs",
    ],
)
def test_scene_paths_cannot_escape_or_alias(tmp_path: Path, path: str) -> None:
    root, value = _bundle(tmp_path)
    value["artifacts"][0]["path"] = path
    _save(root, value, refresh=False)
    assert not verify_scene_bundle(root).valid


def test_scene_symlinks_are_rejected_even_when_content_matches(tmp_path: Path) -> None:
    root, _ = _bundle(tmp_path)
    outside = tmp_path / "outside.mjs"
    shutil.move(root / "scene.mjs", outside)
    (root / "scene.mjs").symlink_to(outside)
    receipt = verify_scene_bundle(root)
    assert not receipt.valid and any("symlink" in error for error in receipt.errors)
    alias = tmp_path / "alias"
    alias.symlink_to(root, target_is_directory=True)
    assert not verify_scene_bundle(alias).valid


@pytest.mark.parametrize(
    "mutation",
    [
        "duplicate",
        "coerced-bytes",
        "negative-bytes",
        "native-extension",
        "missing-native",
        "unknown-evidence",
        "qualified",
        "empty-runtime",
        "incomplete-runtime",
    ],
)
def test_scene_contract_rejects_ambiguous_or_overclaimed_records(
    tmp_path: Path, mutation: str
) -> None:
    root, value = _bundle(tmp_path)
    if mutation == "duplicate":
        value["artifacts"].append(value["artifacts"][0])
    elif mutation == "coerced-bytes":
        value["artifacts"][0]["bytes"] = str(value["artifacts"][0]["bytes"])
    elif mutation == "negative-bytes":
        value["artifacts"][0]["bytes"] = -1
    elif mutation == "native-extension":
        value["native_path"] = "scene.glb"
    elif mutation == "missing-native":
        value["native_path"] = None
    elif mutation == "unknown-evidence":
        value["evidence_level"] = "E3"
    elif mutation == "qualified":
        value["application_qualified"] = True
    elif mutation == "empty-runtime":
        value["runtime"]["application_version"] = " "
    else:
        del value["runtime"]["capture_method"]
    _save(root, value, refresh=False)
    assert not verify_scene_bundle(root).valid


@pytest.mark.parametrize(
    "payload",
    [
        b"bad",
        b"glTF" + bytes(16),
        _glb()[:-1],
        _glb() + b"junk",
        struct.pack("<4sII", b"glTF", 2, 12),
    ],
)
def test_malformed_glb_is_rejected(tmp_path: Path, payload: bytes) -> None:
    root, value = _bundle(tmp_path, validator=False)
    (root / "scene.glb").write_bytes(payload)
    _save(root, value)
    assert not verify_scene_bundle(root).valid


@pytest.mark.parametrize(
    "uri",
    [
        "https://example.org/model.bin",
        "../../private.bin",
        "data:application/octet-stream;base64,AA==",
    ],
)
def test_glb_profile_requires_embedded_resources(tmp_path: Path, uri: str) -> None:
    root, value = _bundle(tmp_path, validator=False)
    document = {"asset": {"version": "2.0"}, "buffers": [{"byteLength": 36, "uri": uri}]}
    (root / "scene.glb").write_bytes(_glb(document))
    _save(root, value)
    receipt = verify_scene_bundle(root)
    assert not receipt.valid and any("URI" in error for error in receipt.errors)


@pytest.mark.parametrize(
    "document",
    [
        {"asset": {"version": "1.0"}},
        {"asset": {"version": "2.0"}, "buffers": [{"byteLength": 1000}]},
        {
            "asset": {"version": "2.0"},
            "buffers": [{"byteLength": 36}],
            "bufferViews": [{"buffer": 0, "byteOffset": 30, "byteLength": 36}],
        },
        {
            "asset": {"version": "2.0"},
            "buffers": [{"byteLength": 36}],
            "images": [{"bufferView": 0}],
        },
    ],
)
def test_glb_buffer_and_image_bounds_are_checked(tmp_path: Path, document: dict[str, Any]) -> None:
    root, value = _bundle(tmp_path, validator=False)
    (root / "scene.glb").write_bytes(_glb(document))
    _save(root, value)
    assert not verify_scene_bundle(root).valid


@pytest.mark.parametrize("mutation", ["wrong-scene", "wrong-version", "bool-count", "failed"])
def test_validator_report_binding_and_errors(tmp_path: Path, mutation: str) -> None:
    root, value = _bundle(tmp_path)
    report_path = root / "validator-report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if mutation == "wrong-scene":
        report["scene_sha256"] = "sha256:" + "0" * 64
    elif mutation == "wrong-version":
        report["report"]["validatorVersion"] = "different"
    elif mutation == "bool-count":
        report["report"]["issues"]["numErrors"] = False
    else:
        report["report"]["issues"]["numErrors"] = 1
    report_path.write_text(json.dumps(report), encoding="utf-8")
    _save(root, value)
    receipt = verify_scene_bundle(root)
    assert not receipt.valid
    assert receipt.validator_report_status == (
        "reported-fail" if mutation == "failed" else "invalid"
    )


def test_missing_validator_report_is_explicit_not_full_format_validation(tmp_path: Path) -> None:
    root, _ = _bundle(tmp_path, validator=False)
    receipt = verify_scene_bundle(root)
    assert receipt.valid and receipt.validator_report_status == "not-provided"
    assert any("Khronos" in warning for warning in receipt.warnings)


def test_failed_attempt_is_retained_without_invented_scene(tmp_path: Path) -> None:
    root, value = _bundle(tmp_path, validator=False)
    for path in root.iterdir():
        path.unlink()
    value.update(
        attempt_status="failed",
        error="Blender process timed out",
        native_path=None,
        exchange_path=None,
    )
    _save(root, value)
    receipt = verify_scene_bundle(root)
    assert receipt.valid and receipt.attempt_status == "failed"
    assert receipt.attempt_id == value["attempt_id"]
    assert receipt.attempt_error == "Blender process timed out"
    assert not receipt.errors and not receipt.glb_diagnostics
    assert not receipt.application_qualified


def test_failed_attempt_retains_truthful_validator_failure(tmp_path: Path) -> None:
    root, value = _bundle(tmp_path)
    value.update(attempt_status="failed", error="GLB format validation failed")
    path = root / "validator-report.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    report["report"]["issues"]["numErrors"] = 1
    path.write_text(json.dumps(report), encoding="utf-8")
    _save(root, value)
    receipt = verify_scene_bundle(root)
    assert receipt.valid and receipt.attempt_status == "failed"
    assert receipt.validator_report_status == "reported-fail" and not receipt.errors
    assert receipt.attempt_error == "GLB format validation failed"
    value.update(attempt_status="success", error=None)
    _save(root, value)
    assert not verify_scene_bundle(root).valid


def test_bpy_reference_cannot_impersonate_application_agent(tmp_path: Path) -> None:
    root, value = _bundle(tmp_path, validator=False)
    (root / "scene.mjs").unlink()
    (root / "scene.blend").write_bytes(b"BLENDER-v500" + bytes(8))
    value.update(condition_id="blender-bpy-reference", native_path="scene.blend")
    value["runtime"].update(application="Blender", control_method="python-script")
    _save(root, value)
    assert verify_scene_bundle(root).valid
    value["evidence_kind"] = "model-attempt"
    value["runtime"].update(model_id="example/model", model_revision="immutable-test")
    _save(root, value)
    assert not verify_scene_bundle(root).valid

    value.update(
        condition_id="blender-app",
        evidence_kind="reference-fixture",
        trajectory_path="trajectory.json",
    )
    value["runtime"]["control_method"] = "structured-tools"
    (root / "trajectory.json").write_text(
        json.dumps(
            {
                "schema_version": "0.1.0",
                "evidence_kind": "reference-fixture",
                "events": [],
                "qualified": True,
            }
        ),
        encoding="utf-8",
    )
    _save(root, value)
    assert not verify_scene_bundle(root).valid


def test_manifest_parse_failure_returns_a_receipt(tmp_path: Path) -> None:
    root = tmp_path / "broken"
    root.mkdir()
    (root / "scene-submission.json").write_text(
        '{"schema_version":"0.1.0","schema_version":"bad"}', encoding="utf-8"
    )
    receipt = verify_scene_bundle(root)
    assert not receipt.valid and receipt.attempt_status == "unreadable"
    assert any("duplicate" in error for error in receipt.errors)
    with pytest.raises(ValueError, match="duplicate"):
        load_scene_submission(root / "scene-submission.json")


def test_existing_artifact_records_and_nested_bundles_are_supported(tmp_path: Path) -> None:
    root, value = _bundle(tmp_path, validator=False)
    (root / "native").mkdir()
    (root / "scene.mjs").rename(root / "native/scene.mjs")
    value["native_path"] = "native/scene.mjs"
    (root / "diagnostic.txt").write_text("Retained auxiliary output", encoding="utf-8")
    _save(root, value)
    manifest = SceneSubmission.model_validate(
        {
            **value,
            "artifacts": tuple(ArtifactRecord.model_validate(item) for item in value["artifacts"]),
        }
    )
    assert manifest.native_path == "native/scene.mjs"
    assert verify_scene_bundle(root).valid


@pytest.mark.parametrize(
    "mutation",
    [
        "blank-id",
        "not-an-array",
        "not-an-object",
        "role-missing",
        "native-type",
        "exchange-media",
        "failure-without-error",
        "missing-model",
        "oversized-claim",
        "missing-runtime-key",
    ],
)
def test_intake_contract_requires_unambiguous_identity_and_roles(
    tmp_path: Path, mutation: str
) -> None:
    root, value = _bundle(tmp_path, validator=False)
    if mutation == "blank-id":
        value["attempt_id"] = " "
    elif mutation == "not-an-array":
        value["artifacts"] = {}
    elif mutation == "not-an-object":
        value["artifacts"] = ["scene.glb"]
    elif mutation == "role-missing":
        value["native_path"] = "missing.mjs"
    elif mutation == "native-type":
        (root / "scene.mjs").rename(root / "scene.txt")
        value["native_path"] = "scene.txt"
        _save(root, value)
    elif mutation == "exchange-media":
        next(item for item in value["artifacts"] if item["path"] == "scene.glb")["media_type"] = (
            "image/png"
        )
    elif mutation == "failure-without-error":
        value["attempt_status"] = "failed"
    elif mutation == "missing-model":
        value["evidence_kind"] = "model-attempt"
    elif mutation == "oversized-claim":
        value["artifacts"][0]["bytes"] = scenes.MAX_FILE_BYTES + 1
    else:
        value["runtime"].pop("capture_method")
        value["runtime"]["another_key"] = "another value"
    _save(root, value, refresh=False)
    assert not verify_scene_bundle(root).valid


@pytest.mark.parametrize(
    "raw",
    [b"[]", b'{"x":NaN}', b'{"x":1e999}', b"\xff", b'{"x":' + b"[" * 70 + b"0" + b"]" * 70 + b"}"],
)
def test_json_malformed_nonfinite_and_excessive_nesting_fail(tmp_path: Path, raw: bytes) -> None:
    root = tmp_path / "json"
    root.mkdir()
    (root / "scene-submission.json").write_bytes(raw)
    assert not verify_scene_bundle(root).valid


def test_file_and_directory_resource_limits_precede_content_processing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, value = _bundle(tmp_path, validator=False)
    monkeypatch.setattr(scenes, "MAX_FILE_BYTES", 1_000)
    (root / "scene.mjs").write_bytes(b"x" * 1_001)
    assert any("byte budget" in error for error in verify_scene_bundle(root).errors)
    _save(root, value)
    monkeypatch.setattr(scenes, "MAX_FILE_BYTES", 10_000)
    monkeypatch.setattr(scenes, "MAX_ARTIFACTS", 1)
    assert any("directory-entry" in error for error in verify_scene_bundle(root).errors)


def test_json_chunk_size_is_bounded_independently_of_binary_size(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, value = _bundle(tmp_path, validator=False)
    (root / "scene.glb").write_bytes(
        _glb({"asset": {"version": "2.0"}, "extras": "x" * 4_000}, binary=b"")
    )
    _save(root, value)
    monkeypatch.setattr(scenes, "MAX_JSON_BYTES", 2_000)
    assert any("JSON exceeds" in error for error in verify_scene_bundle(root).errors)


@pytest.mark.parametrize(
    "mutation", ["truncated-chunk", "unaligned", "unknown-first", "extra-chunk"]
)
def test_glb_chunk_framing_is_checked(tmp_path: Path, mutation: str) -> None:
    root, value = _bundle(tmp_path, validator=False)
    payload = bytearray(_glb())
    if mutation == "truncated-chunk":
        payload += bytes(4)
    elif mutation == "unaligned":
        struct.pack_into("<I", payload, 12, 3)
    elif mutation == "unknown-first":
        struct.pack_into("<I", payload, 16, 0)
    else:
        payload += struct.pack("<II", 0, 0)
    struct.pack_into("<I", payload, 8, len(payload))
    (root / "scene.glb").write_bytes(payload)
    _save(root, value)
    assert not verify_scene_bundle(root).valid


@pytest.mark.parametrize(
    "fields",
    [
        {"buffers": [{"byteLength": 36}, {"byteLength": 36}]},
        {"buffers": [{"byteLength": True}]},
        {},
        {"buffers": [{"byteLength": 36}], "bufferViews": {}},
        {"buffers": [{"byteLength": 36}], "bufferViews": [False]},
        {"buffers": [{"byteLength": 36}], "nodes": {}},
    ],
)
def test_unsupported_glb_resource_shapes_fail(tmp_path: Path, fields: dict[str, Any]) -> None:
    root, value = _bundle(tmp_path, validator=False)
    (root / "scene.glb").write_bytes(_glb({"asset": {"version": "2.0"}, **fields}))
    _save(root, value)
    assert not verify_scene_bundle(root).valid


def test_valid_embedded_image_reference_is_only_a_format_diagnostic(tmp_path: Path) -> None:
    root, value = _bundle(tmp_path, validator=False)
    document = {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": 36}],
        "bufferViews": [{"buffer": 0, "byteLength": 36}],
        "images": [{"bufferView": 0, "mimeType": "image/png"}],
    }
    (root / "scene.glb").write_bytes(_glb(document))
    _save(root, value)
    receipt = verify_scene_bundle(root)
    assert receipt.valid
    # Intake verifies bounds; a real Khronos/decoder check would reject these fake PNG bytes.
    assert receipt.validator_report_status == "not-provided"
    assert not receipt.empirical_claim_permitted


def test_application_trace_does_not_qualify_a_self_described_model_attempt(tmp_path: Path) -> None:
    root, value = _bundle(tmp_path, validator=False)
    (root / "scene.mjs").unlink()
    (root / "scene.blend").write_bytes(b"BLENDER-v500" + bytes(8))
    value.update(
        condition_id="blender-app", native_path="scene.blend", evidence_kind="model-attempt"
    )
    value["runtime"].update(
        application="Blender",
        control_method="structured-tools",
        model_id="example/model",
        model_revision="test",
    )
    _save(root, value)
    assert not verify_scene_bundle(root).valid  # A successful application attempt needs a trace.
    value["trajectory_path"] = "trajectory.json"
    trace = {
        "schema_version": "0.1.0",
        "evidence_kind": "model-attempt",
        "events": [
            {
                "index": 0,
                "timestamp": "2026-12-15T00:00:00Z",
                "action": {"type": "inspect"},
                "state_hash": file_hash(root / "scene.glb"),
            }
        ],
    }
    path = root / "trajectory.json"
    path.write_text(json.dumps(trace), encoding="utf-8")
    _save(root, value)
    receipt = verify_scene_bundle(root)
    assert (
        receipt.valid
        and not receipt.application_qualified
        and not receipt.empirical_claim_permitted
    )
    value["runtime"]["control_method"] = "gui"
    _save(root, value)
    assert not verify_scene_bundle(root).valid
    value["runtime"]["control_method"] = "structured-tools"
    trace["events"][0]["index"] = 1
    path.write_text(json.dumps(trace), encoding="utf-8")
    _save(root, value)
    assert not verify_scene_bundle(root).valid
    trace["events"] = []
    path.write_text(json.dumps(trace), encoding="utf-8")
    _save(root, value)
    assert not verify_scene_bundle(root).valid


@pytest.mark.parametrize("kind", ["empty-source", "invalid-native-blend"])
def test_required_native_file_needs_basic_format_evidence(tmp_path: Path, kind: str) -> None:
    root, value = _bundle(tmp_path, validator=False)
    if kind == "empty-source":
        (root / "scene.mjs").write_text("  ", encoding="utf-8")
    else:
        (root / "scene.mjs").unlink()
        (root / "scene.blend").write_bytes(b"not a Blender file")
        value.update(condition_id="blender-bpy-reference", native_path="scene.blend")
        value["runtime"].update(application="Blender", control_method="python-script")
    _save(root, value)
    assert not verify_scene_bundle(root).valid


def test_manifest_symlink_directory_and_self_listing_are_rejected(tmp_path: Path) -> None:
    root, value = _bundle(tmp_path, validator=False)
    path = root / "scene-submission.json"
    value["artifacts"].append(
        {
            "path": path.name,
            "media_type": "application/json",
            "sha256": file_hash(path),
            "bytes": path.stat().st_size,
        }
    )
    _save(root, value, refresh=False)
    assert any("cannot list itself" in error for error in verify_scene_bundle(root).errors)
    outside = tmp_path / "manifest.json"
    path.rename(outside)
    path.symlink_to(outside)
    assert not verify_scene_bundle(root).valid
    with pytest.raises(ValueError, match="symlink"):
        load_scene_submission(path)
    path.unlink()
    path.mkdir()
    assert not verify_scene_bundle(root).valid
