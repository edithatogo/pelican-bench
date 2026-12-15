"""Create reviewed native cycling contexts and motion, never an MCP attempt.

The environment recipe is the public primitive data retained by the Three.js
reference producer. Native bpy independently constructs the rider, environment
objects and transform keyframes from that data. This fixture reuse cannot
establish independent generation, application-control or physical validity.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_blender_scene_fixture import (
    create_scene,
    file_sha256,
    linear_colour,
    native_position,
    object_counts,
)

SCENARIOS = (
    "beach-footpath",
    "velodrome",
    "enduro-world-championships",
    "belgian-cobbled-classic",
)
FPS = 12
DURATION = 4


def check_exporter_capabilities() -> None:
    """Fail clearly before writes if this Blender cannot export the profile."""
    properties = bpy.ops.export_scene.gltf.get_rna_type().properties
    required = (
        "export_animation_mode",
        "export_anim_scene_split_object",
        "export_force_sampling",
        "export_frame_range",
        "export_frame_step",
        "export_anim_slide_to_zero",
        "export_current_frame",
    )
    missing = [name for name in required if name not in properties]
    if not missing and "SCENE" not in {
        item.identifier for item in properties["export_animation_mode"].enum_items
    }:
        missing.append("export_animation_mode=SCENE")
    if missing:
        raise RuntimeError(
            f"Blender {bpy.app.version_string} exporter cannot produce the cycling profile; "
            f"missing {', '.join(missing)}. The reference runtime is Blender 4.3.2."
        )


def require_unsealed(directory: Path) -> None:
    if directory.is_symlink():
        raise ValueError("Output must be a real directory")
    for name in ("scene-submission.json", "cycling-submission.json"):
        path = directory / name
        if path.exists() or path.is_symlink():
            raise ValueError(f"Refusing to overwrite a sealed bundle: {directory}")


def material(name: str, colour: int) -> bpy.types.Material:
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    result.diffuse_color = linear_colour(colour)
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = linear_colour(colour)
    shader.inputs["Metallic"].default_value = 0
    shader.inputs["Roughness"].default_value = 0.9
    return result


def empty(name: str, parent: bpy.types.Object | None = None) -> bpy.types.Object:
    result = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(result)
    result.parent = parent
    result.rotation_mode = "QUATERNION"
    return result


def finish(name: str, mat: bpy.types.Material) -> bpy.types.Object:
    result = bpy.context.object
    result.name = name
    result.data.materials.append(mat)
    result.rotation_mode = "QUATERNION"
    return result


def unit_mesh(kind: str, name: str, mat: bpy.types.Material) -> bpy.types.Object:
    if kind == "box":
        bpy.ops.mesh.primitive_cube_add(size=1)
    elif kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=1, radius2=0, depth=1)
    elif kind in ("cylinder", "bar"):
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=1, depth=1)
    else:
        raise ValueError(f"Unknown reference primitive: {kind}")
    result = finish(name, mat)
    if kind != "box":
        for polygon in result.data.polygons:
            polygon.use_smooth = True
    return result


def set_bar(obj: bpy.types.Object, start: list, end: list, radius: float) -> None:
    a, b = Vector(native_position(start)), Vector(native_position(end))
    direction = b - a
    obj.location = (a + b) / 2
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    obj.scale = radius, radius, direction.length


def make_context(recipe: list[dict]) -> None:
    materials = {}
    for item in recipe:
        colour = item["colour"]
        if colour not in materials:
            materials[colour] = material(f"context-{colour:06x}", colour)
        if item["kind"] == "mesh":
            data = bpy.data.meshes.new(item["name"])
            values = item["vertices"]
            faces = item["faces"]
            data.from_pydata(
                [native_position(values[index : index + 3]) for index in range(0, len(values), 3)],
                [],
                [faces[index : index + 3] for index in range(0, len(faces), 3)],
            )
            data.update()
            obj = bpy.data.objects.new(item["name"], data)
            bpy.context.collection.objects.link(obj)
            obj.data.materials.append(materials[colour])
        else:
            obj = unit_mesh(item["kind"], item["name"], materials[colour])
        obj.location = native_position(item["position"])
        scale = item["scale"]
        obj.scale = scale[0], scale[2], scale[1]
        if item["kind"] == "bar":
            set_bar(obj, item["position"], item["end"], item["radius"])


def rider_pose(scenario: str, time: float) -> dict:
    x = time - 2
    y = 0.015
    if scenario == "enduro-world-championships":
        y = 0.40 - 0.15 * x
    elif scenario == "velodrome":
        y = 0.2025
    elif scenario == "belgian-cobbled-classic":
        y = 0.075 + 0.012 * math.sin(time * math.pi * 8)
    return {
        "position": [x, y, 0],
        "roll": -math.atan(0.15) if scenario == "enduro-world-championships" else 0,
        "wheel": -time / 0.745,
        "crank": math.pi / 4 + (0 if scenario == "enduro-world-championships" else -time / 1.49),
    }


def leg_pose(phase: float, z: float) -> dict:
    hip = [0.10, 2.02, z]
    pedal = [math.cos(phase) * 0.30, 0.78 + math.sin(phase) * 0.30, z]
    ankle = [pedal[0], pedal[1] + 0.09, z]
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    distance = math.hypot(dx, dy)
    offset = math.sqrt(max(0, 0.80**2 - (distance / 2) ** 2))
    knee = [
        (hip[0] + ankle[0]) / 2 - dy / distance * offset,
        (hip[1] + ankle[1]) / 2 + dx / distance * offset,
        z,
    ]
    return {
        "hip": hip,
        "pedal": pedal,
        "ankle": ankle,
        "knee": knee,
        "foot": [pedal[0] + 0.07, pedal[1] + 0.05, z],
    }


def build_scene(scenario: str, recipe: list[dict]) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials = create_scene()
    if scenario == "enduro-world-championships":
        colour = linear_colour(0x157F7A)
        materials["frame"].diffuse_color = colour
        materials["frame"].node_tree.nodes.get("Principled BSDF").inputs[
            "Base Color"
        ].default_value = colour
    original = list(bpy.context.scene.objects)
    rider = empty("rider_motion")
    for obj in original:
        obj.parent = rider
    bpy.context.view_layer.update()
    wheels = []
    marker_material = material("rotation-marker", 0xFFDC5E)
    for name, x in (("rear", -1.25), ("front", 1.25)):
        wheel = empty(f"wheel_{name}_motion", rider)
        wheel.location = native_position([x, 0.73, 0])
        bpy.context.view_layer.update()
        for obj in original:
            if obj.name.startswith(f"{name}-"):
                world = obj.matrix_world.copy()
                obj.parent = wheel
                obj.matrix_world = world
        marker = unit_mesh("box", f"{name}-rotation-marker", marker_material)
        marker.parent = wheel
        marker.location = native_position([0, 0.68, 0.075])
        marker.scale = 0.12, 0.08, 0.05
        wheels.append(wheel)
    limbs = []
    for side in (-1, 1):
        for name in (
            f"crank-{side}",
            f"pedal-{side}",
            f"leg-{side}-upper",
            f"leg-{side}-lower",
            f"foot-{side}",
        ):
            bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
        objects = {}
        for part, mat, dimensions in (
            ("crank", "metal", None),
            ("upper", "beak", None),
            ("lower", "beak", None),
            ("pedal", "tyre", [0.32, 0.07, 0.20]),
            ("foot", "beak", [0.32, 0.07, 0.22]),
        ):
            obj = unit_mesh(
                "box" if dimensions else "cylinder",
                f"{part}_{'near' if side == 1 else 'far'}_motion",
                materials[mat],
            )
            obj.parent = rider
            if dimensions:
                obj.scale = dimensions[0], dimensions[2], dimensions[1]
            objects[part] = obj
        limbs.append((side, objects))
    make_context(recipe)
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = DURATION * FPS + 1
    animated = [rider, *wheels, *(obj for _, limb in limbs for obj in limb.values())]
    for index in range(DURATION * FPS + 1):
        time = index / FPS
        state = rider_pose(scenario, time)
        rider.location = native_position(state["position"])
        rider.rotation_quaternion = Quaternion((0, -1, 0), state["roll"])
        for wheel in wheels:
            wheel.rotation_quaternion = Quaternion((0, -1, 0), state["wheel"])
        for side, objects in limbs:
            leg = leg_pose(state["crank"] + (math.pi if side < 0 else 0), side * 0.24)
            set_bar(objects["crank"], [0, 0.78, side * 0.24], leg["pedal"], 0.035)
            set_bar(objects["upper"], leg["hip"], leg["knee"], 0.06)
            set_bar(objects["lower"], leg["knee"], leg["ankle"], 0.05)
            objects["pedal"].location = native_position(leg["pedal"])
            objects["foot"].location = native_position(leg["foot"])
        for obj in animated:
            for channel in ("location", "rotation_quaternion", "scale"):
                obj.keyframe_insert(data_path=channel, frame=index + 1)
    for obj in animated:
        for curve in obj.animation_data.action.fcurves:
            for key in curve.keyframe_points:
                key.interpolation = "LINEAR"
    scene.frame_set(FPS * DURATION // 2 + 1)
    scene["pelicanbench_scenario_id"] = scenario
    scene["pelicanbench_animation_fixture"] = True


def export(path: Path, animated: bool) -> None:
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        check_existing=False,
        export_format="GLB",
        export_animations=animated,
        export_current_frame=not animated,
        export_animation_mode="SCENE",
        export_anim_scene_split_object=False,
        export_frame_range=True,
        export_frame_step=1,
        export_force_sampling=True,
        export_anim_slide_to_zero=True,
        export_nla_strips_merged_animation_name="cycling-reference",
        export_cameras=False,
        export_lights=False,
        export_texcoords=False,
        export_yup=True,
        export_draco_mesh_compression_enable=False,
    )


def save_fixture(directory: Path, scenario: str, recipe_path: Path) -> None:
    require_unsealed(directory)
    directory.mkdir(parents=True, exist_ok=True)
    native = directory / "scene.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(native), check_existing=False)
    export(directory / "scene.glb", False)
    export(directory / "animation.glb", True)
    (directory / "context-geometry.json").write_bytes(recipe_path.read_bytes())
    metadata = {
        "schema_version": "0.1.0",
        "experiment_id": "pelican-cycling-context/0.1",
        "scenario_id": scenario,
        "evidence_kind": "reference-fixture",
        "condition_id": "blender-bpy-reference",
        "video_condition_id": "blender-bpy-video-reference",
        "empirical_claim_permitted": False,
        "application_control_qualified": False,
        "scene_sha256": file_sha256(directory / "scene.glb"),
        "animation_sha256": file_sha256(directory / "animation.glb"),
        "static_snapshot_time_seconds": 2,
        "animation_start_time_seconds": 0,
        "shared_context_recipe_sha256": file_sha256(recipe_path),
        "motion": {
            "duration_seconds": DURATION,
            "fps": FPS,
            "root_translation": True,
            "wheel_rotation": True,
            "wheel_outer_radius": 0.745,
            "crank_wheel_ratio": 0.5,
            "enduro_coasting": scenario == "enduro-world-championships",
            "leg_motion": "two-segment geometric fixture; no anatomical or contact calibration",
            "physics_assessed": False,
        },
        "runtime": {
            "application": "Blender",
            "application_version": bpy.app.version_string,
            "control_method": "trusted-bpy-reference-script",
            "capture_method": "bundled-gltf-exporter",
            "animation_export_profile": "SCENE; unsplit; frame sampling; zero time origin",
            "python": sys.version.split()[0],
            "blender_build_hash": bpy.app.build_hash.decode("ascii"),
            "fixture_source_sha256": file_sha256(Path(__file__)),
            "rider_source_sha256": file_sha256(
                Path(__file__).with_name("build_blender_scene_fixture.py")
            ),
            "shared_context_recipe_sha256": file_sha256(recipe_path),
        },
    }
    (directory / "fixture-metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    native_hash = file_sha256(native)
    counts = object_counts()
    bpy.ops.wm.open_mainfile(filepath=str(native), load_ui=False, use_scripts=False)
    reopened_counts = object_counts()
    export(directory / "reloaded.glb", False)
    export(directory / "reloaded-animation.glb", True)
    static_equal = file_sha256(directory / "reloaded.glb") == metadata["scene_sha256"]
    animation_equal = (
        file_sha256(directory / "reloaded-animation.glb") == metadata["animation_sha256"]
    )
    native_unchanged = file_sha256(native) == native_hash
    passed = static_equal and animation_equal and native_unchanged and counts == reopened_counts
    receipt = {
        "schema_version": "0.1.0",
        "verification": "blender-cycling-native-reopen/0.1",
        "status": "pass" if passed else "fail",
        "evidence_kind": "reference-fixture",
        "application_control_qualified": False,
        "empirical_claim_permitted": False,
        "native_sha256": native_hash,
        "native_file_unchanged": native_unchanged,
        "static_reexport_bytes_equal": static_equal,
        "animation_reexport_bytes_equal": animation_equal,
        "original_object_counts": counts,
        "reopened_object_counts": reopened_counts,
        "original_scene_sha256": metadata["scene_sha256"],
        "original_animation_sha256": metadata["animation_sha256"],
        "reloaded_scene_sha256": file_sha256(directory / "reloaded.glb"),
        "reloaded_animation_sha256": file_sha256(directory / "reloaded-animation.glb"),
        "script_auto_execution": "disabled",
        "application_version": bpy.app.version_string,
    }
    (directory / "native-reopen-receipt.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
    )
    if not passed:
        raise AssertionError(f"Native reopen changed the cycling fixture: {scenario}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", "--out", required=True, type=Path)
    parser.add_argument("--context-root", required=True, type=Path)
    parser.add_argument("--setting", choices=SCENARIOS)
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    output = options.output.absolute()
    scenarios = (options.setting,) if options.setting else SCENARIOS
    check_exporter_capabilities()
    require_unsealed(output)
    for scenario in scenarios:
        require_unsealed(output / scenario)
    for scenario in scenarios:
        recipe_path = options.context_root / scenario / "context-geometry.json"
        recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
        if recipe.get("schema_version") != "0.1.0" or recipe.get("scenario_id") != scenario:
            raise ValueError("Context recipe identity differs from the requested fixture")
        build_scene(scenario, recipe["geometry"])
        save_fixture(output / scenario, scenario, recipe_path)
    print(
        json.dumps({"status": "pass", "evidence_kind": "reference-fixture", "output": str(output)})
    )


if __name__ == "__main__":
    main()
