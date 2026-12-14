"""Build a trusted static Blender reference; this is not an agent-control run.

Run with Blender, not the project Python interpreter::

    blender --background --factory-startup --python scripts/build_blender_scene_fixture.py \
        -- --output artifacts/blender-reference

The primitives are independently specified public engineering fixtures. Each
saved scene is exported through Blender's bundled Khronos glTF exporter. No
downloaded model, submitted script, network asset, or optional MCP bridge runs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import bpy
from mathutils import Vector

if TYPE_CHECKING:
    from collections.abc import Sequence


def linear_colour(value: int) -> tuple[float, float, float, float]:
    """Convert the reference's sRGB hex colours to Blender linear RGBA."""
    rgb = [(value >> shift & 255) / 255 for shift in (16, 8, 0)]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb], 1.0)


def native_position(value: Sequence[float]) -> tuple[float, float, float]:
    """Map the reference's glTF Y-up coordinates to Blender Z-up coordinates."""
    return value[0], -value[2], value[1]


def require_unsealed(directory: Path) -> None:
    if directory.is_symlink():
        raise ValueError("Output must be a real directory, not a symlink")
    manifest = directory / "scene-submission.json"
    if manifest.exists() or manifest.is_symlink():
        raise ValueError(f"Refusing to overwrite a sealed bundle: {directory}")


def create_scene() -> dict[str, bpy.types.Material]:
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    materials: dict[str, bpy.types.Material] = {}
    for name, colour in {
        "feather": 0xF8F6ED,
        "wing": 0xC9CED3,
        "beak": 0xF4B942,
        "pouch": 0xE89D3D,
        "tyre": 0x20242A,
        "metal": 0x64748B,
        "frame": 0xDC2626,
    }.items():
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        material.diffuse_color = linear_colour(colour)
        principled = material.node_tree.nodes.get("Principled BSDF")
        principled.inputs["Base Color"].default_value = linear_colour(colour)
        principled.inputs["Roughness"].default_value = 0.8
        principled.inputs["Metallic"].default_value = 0.0
        materials[name] = material

    def finish(name: str, material: str) -> bpy.types.Object:
        obj = bpy.context.object
        obj.name = name
        obj.data.materials.append(materials[material])
        for polygon in obj.data.polygons:
            polygon.use_smooth = True
        return obj

    def ellipsoid(
        name: str, material: str, position: Sequence[float], scale: Sequence[float]
    ) -> bpy.types.Object:
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=24, ring_count=16, radius=1, location=native_position(position)
        )
        obj = finish(name, material)
        obj.scale = scale[0], scale[2], scale[1]
        return obj

    def box(name: str, material: str, position: Sequence[float], size: Sequence[float]) -> None:
        bpy.ops.mesh.primitive_cube_add(size=1, location=native_position(position))
        obj = finish(name, material)
        obj.scale = size[0], size[2], size[1]
        for polygon in obj.data.polygons:
            polygon.use_smooth = False

    def bar(
        name: str, start: Sequence[float], end: Sequence[float], radius: float, material: str
    ) -> None:
        a, b = Vector(native_position(start)), Vector(native_position(end))
        direction = b - a
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=12, radius=radius, depth=direction.length, location=(a + b) / 2
        )
        obj = finish(name, material)
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = direction.to_track_quat("Z", "Y")

    for name, x in (("rear", -1.25), ("front", 1.25)):
        for part, major, minor, segments, material in (
            ("tyre", 0.68, 0.065, 12, "tyre"),
            ("rim", 0.59, 0.025, 8, "metal"),
        ):
            bpy.ops.mesh.primitive_torus_add(
                major_radius=major,
                minor_radius=minor,
                major_segments=48,
                minor_segments=segments,
                location=native_position((x, 0.73, 0)),
                rotation=(math.pi / 2, 0, 0),
            )
            finish(f"{name}-{part}", material)
        bar(f"{name}-axle", (x, 0.73, -0.10), (x, 0.73, 0.10), 0.06, "metal")
        for index in range(12):
            angle = index * math.pi / 6
            bar(
                f"{name}-spoke-{index}",
                (x, 0.73, 0),
                (x + math.cos(angle) * 0.59, 0.73 + math.sin(angle) * 0.59, 0),
                0.012,
                "metal",
            )

    rear, crank, seat, steering = (-1.25, 0.73, 0), (0, 0.78, 0), (-0.35, 1.78, 0), (0.83, 1.78, 0)
    for index, (a, b) in enumerate(
        (
            (rear, crank),
            (rear, seat),
            (seat, crank),
            (seat, steering),
            (crank, steering),
            (steering, (1.25, 0.73, 0)),
        )
    ):
        bar(f"frame-{index}", a, b, 0.055, "frame")
    ellipsoid("saddle", "tyre", (-0.35, 1.90, 0), (0.32, 0.07, 0.16))
    bar("handlebar-stem", steering, (0.95, 2.18, 0), 0.045, "metal")
    bar("handlebar", (0.95, 2.18, -0.28), (0.95, 2.18, 0.28), 0.045, "tyre")
    bar("crank-axle", (0, 0.78, -0.24), (0, 0.78, 0.24), 0.045, "metal")
    for z in (-0.24, 0.24):
        direction = -1 if z < 0 else 1
        bar(f"crank-{direction}", (0, 0.78, z), (direction * 0.25, 0.96, z), 0.035, "metal")
        box(f"pedal-{direction}", "tyre", (direction * 0.25, 0.96, z), (0.32, 0.07, 0.20))
        bar(f"leg-{direction}-upper", (0.10, 2.02, z), (0.42, 1.48, z), 0.06, "beak")
        bar(f"leg-{direction}-lower", (0.42, 1.48, z), (direction * 0.25, 1.06, z), 0.05, "beak")
        box(f"foot-{direction}", "beak", (direction * 0.25 + 0.05, 1.04, z), (0.32, 0.07, 0.22))

    ellipsoid("body", "feather", (-0.15, 2.40, 0), (0.90, 0.57, 0.43))
    ellipsoid("tail", "feather", (-1.00, 2.40, 0), (0.38, 0.13, 0.20)).rotation_euler.y = -0.25
    for z in (-0.39, 0.39):
        ellipsoid(f"wing-{z}", "wing", (-0.30, 2.44, z), (0.62, 0.25, 0.11))
    ellipsoid("neck", "feather", (0.40, 2.88, 0), (0.24, 0.50, 0.25)).rotation_euler.y = -0.25
    ellipsoid("head", "feather", (0.67, 3.28, 0), (0.32, 0.25, 0.26))
    bpy.ops.mesh.primitive_cone_add(
        vertices=4,
        radius1=0.15,
        radius2=0,
        depth=1.05,
        location=native_position((1.27, 3.20, 0)),
        rotation=(0, math.pi / 2, 0),
    )
    finish("bill", "beak")
    ellipsoid("pouch", "pouch", (1.12, 3.04, 0), (0.46, 0.15, 0.15))
    for z in (-0.235, 0.235):
        ellipsoid(f"eye-{z}", "tyre", (0.76, 3.33, z), (0.045, 0.045, 0.025))
    bpy.context.scene["pelicanbench_evidence_kind"] = "reference-fixture"
    bpy.context.scene["pelicanbench_application_control_qualified"] = False
    return materials


def file_sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def object_counts() -> dict[str, int]:
    objects = bpy.context.scene.objects
    return {"objects": len(objects), "meshes": sum(obj.type == "MESH" for obj in objects)}


def export_glb(path: Path) -> None:
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        check_existing=False,
        export_format="GLB",
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_texcoords=False,
        export_yup=True,
        export_draco_mesh_compression_enable=False,
    )


def save_fixture(directory: Path, fixture_id: str) -> dict:
    require_unsealed(directory)
    directory.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(directory / "scene.blend"), check_existing=False)
    export_glb(directory / "scene.glb")
    metadata = {
        "schema_version": "0.1.0",
        "fixture_id": fixture_id,
        "evidence_kind": "reference-fixture",
        "condition_id": "blender-bpy-reference",
        "empirical_claim_permitted": False,
        "application_control_qualified": False,
        "scene_sha256": file_sha256(directory / "scene.glb"),
        "runtime": {
            "application": "Blender",
            "application_version": bpy.app.version_string,
            "control_method": "trusted-bpy-reference-script",
            "capture_method": "bundled-gltf-exporter",
            "python": sys.version.split()[0],
            "blender_build_hash": bpy.app.build_hash.decode("ascii"),
            "fixture_source_sha256": file_sha256(Path(__file__)),
        },
    }
    (directory / "fixture-metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    return {
        "native_sha256": file_sha256(directory / "scene.blend"),
        "scene_sha256": metadata["scene_sha256"],
        "object_counts": object_counts(),
    }


def verify_native_reopen(directory: Path, expected: dict) -> None:
    """Reopen the saved native state and compare an export on this runtime."""
    require_unsealed(directory)
    native = directory / "scene.blend"
    result = bpy.ops.wm.open_mainfile(filepath=str(native), load_ui=False, use_scripts=False)
    if "FINISHED" not in result:
        raise RuntimeError(f"Could not reopen native fixture: {native}")
    reopened_counts = object_counts()
    reloaded = directory / "reloaded.glb"
    export_glb(reloaded)
    native_hash = file_sha256(native)
    reloaded_hash = file_sha256(reloaded)
    unchanged = native_hash == expected["native_sha256"]
    same_export = reloaded_hash == expected["scene_sha256"]
    passed = unchanged and same_export and reopened_counts == expected["object_counts"]
    receipt = {
        "schema_version": "0.1.0",
        "verification": "blender-native-reopen/0.1",
        "status": "pass" if passed else "fail",
        "evidence_kind": "reference-fixture",
        "condition_id": "blender-bpy-reference",
        "empirical_claim_permitted": False,
        "application_control_qualified": False,
        "native_path": "scene.blend",
        "original_native_sha256": expected["native_sha256"],
        "native_sha256": native_hash,
        "native_file_unchanged": unchanged,
        "original_scene_sha256": expected["scene_sha256"],
        "reloaded_path": "reloaded.glb",
        "reloaded_sha256": reloaded_hash,
        "reexport_bytes_equal": same_export,
        "original_object_counts": expected["object_counts"],
        "reopened_object_counts": reopened_counts,
        "script_auto_execution": "disabled",
        "load_ui": False,
        "application_version": bpy.app.version_string,
    }
    (directory / "native-reopen-receipt.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
    )
    if not passed:
        raise AssertionError(f"Native reopen changed the fixture: {directory}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", "--out", required=True, type=Path)
    arguments = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    output = arguments.output.absolute()
    require_unsealed(output)
    for variant in ("initial", "colour-edit"):
        require_unsealed(output / variant)
    materials = create_scene()
    initial = save_fixture(output / "initial", "initial")
    # The requested follow-up changes only the frame material, preserving all
    # objects and geometry. This is a fixture locality check, not learned repair.
    green = linear_colour(0x166534)
    materials["frame"].diffuse_color = green
    materials["frame"].node_tree.nodes.get("Principled BSDF").inputs[
        "Base Color"
    ].default_value = green
    colour_edit = save_fixture(output / "colour-edit", "colour-edit")
    # Complete both saves before reopening either, because open_mainfile replaces
    # the active Blender data and invalidates the original material references.
    for fixture_id, expected in (("initial", initial), ("colour-edit", colour_edit)):
        verify_native_reopen(output / fixture_id, expected)
    print(
        json.dumps(
            {
                "status": "pass",
                "evidence_kind": "reference-fixture",
                "native_reopen_checks": 2,
                "output": str(output),
            }
        )
    )


if __name__ == "__main__":
    main()
