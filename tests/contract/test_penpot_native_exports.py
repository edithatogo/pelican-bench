"""Editable archive readback rejects valid ZIPs that do not contain the recorded scene."""

import copy
import hashlib
import importlib.util
import json
import sys
import zipfile
from pathlib import Path
from string import digits

import pytest

pytestmark = pytest.mark.contract
ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = (
    "beach-footpath",
    "velodrome",
    "enduro-world-championships",
    "belgian-cobbled-classic",
)
ZERO = "00000000-0000-0000-0000-000000000000"
IDENTITY = {"a": 1, "b": 0, "c": 0, "d": 1, "e": 0, "f": 0}


def load_runner():
    spec = importlib.util.spec_from_file_location(
        "penpot_export_runner", ROOT / "adapters/penpot/qualification/run_native.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def bounds(x, y, width, height):
    return {
        "x": x,
        "y": y,
        "width": width,
        "height": height,
        "selrect": {
            "x": x,
            "y": y,
            "width": width,
            "height": height,
            "x1": x,
            "y1": y,
            "x2": x + width,
            "y2": y + height,
        },
        "points": [
            {"x": x, "y": y},
            {"x": x + width, "y": y},
            {"x": x + width, "y": y + height},
            {"x": x, "y": y + height},
        ],
        "transform": IDENTITY,
        "transformInverse": IDENTITY,
        "rotation": 0,
        "flipX": None,
        "flipY": None,
    }


def case(number, phase):
    scenario = SCENARIOS[number - 1]
    ids = [f"00000000-0000-0000-{number:04d}-{i:012d}" for i in range(1, 6)]
    file_id, page_id, board_id, frame_id, wheel_id = ids
    stroke = {
        "strokeColor": "#2575c4" if phase == "initial" else "#db3545",
        "strokeOpacity": 1,
        "strokeStyle": "solid",
        "strokeAlignment": "center",
        "strokeWidth": 10,
        "strokeWidthTop": 10,
        "strokeWidthRight": 10,
        "strokeWidthBottom": 10,
        "strokeWidthLeft": 10,
    }
    common = {
        "pageId": page_id,
        "frameId": board_id,
        "parentId": board_id,
        "constraintsH": "left",
        "constraintsV": "top",
        "proportion": 1,
        "proportionLock": False,
    }
    frame = {
        **common,
        **bounds(10, 20, 30, 40),
        "id": frame_id,
        "name": "bicycle-frame",
        "type": "path",
        "x": None,
        "y": None,
        "width": None,
        "height": None,
        "content": "M10.0,20.0L40.0,60.0C20.0,40.0,30.0,50.0,10.0,20.0Z",
        "fills": [],
        "strokes": [stroke],
    }
    wheel = {
        **common,
        **bounds(100, 200, 60, 60),
        "id": wheel_id,
        "name": "rear-wheel",
        "type": "circle",
        "fills": [{"fillColor": "#263238", "fillOpacity": 1}],
        "strokes": [],
    }
    board = {
        **bounds(0, 0, 640, 480),
        "id": board_id,
        "pageId": page_id,
        "parentId": ZERO,
        "frameId": ZERO,
        "type": "frame",
        "name": f"PelicanBench-reference-native-{scenario}",
        "fills": [{"fillColor": "#ffffff", "fillOpacity": 1}],
        "strokes": [],
        "shapes": [frame_id, wheel_id],
    }
    root = {
        **bounds(0, 0, 0.01, 0.01),
        "id": ZERO,
        "pageId": page_id,
        "parentId": ZERO,
        "frameId": ZERO,
        "type": "frame",
        "name": "Root Frame",
        "fills": [{"fillColor": "#FFFFFF", "fillOpacity": 1}],
        "strokes": [],
        "shapes": [board_id],
    }
    shapes = []
    for shape in (frame, wheel):
        api = {key: copy.deepcopy(shape[key]) for key in ("id", "name", "fills", "strokes")}
        api.update({key: shape["selrect"][key] for key in ("x", "y", "width", "height")})
        api["type"] = "path" if shape is frame else "ellipse"
        for fill in api["fills"]:
            fill["fillColorGradient"] = None
        for item in api["strokes"]:
            item.update(strokeWidthType="simple", strokeColorGradient=None)
        if shape is frame:
            api["d"] = "M10,20L40,60C20,40,30,50,10,20Z"
        shapes.append(api)
    state = {
        "schema_version": "0.1.0",
        "condition_id": "penpot-app",
        "attempt_id": f"native-{scenario}",
        "experiment_id": "pelican-cycling-context/0.1",
        "scenario_id": scenario,
        "media_stage": "static-2d",
        "application_version": "2.20.0",
        "application_qualified": False,
        "evidence_kind": "reference-fixture",
        "file_id": file_id,
        "page_id": page_id,
        "board_id": board_id,
        "frame_id": frame_id,
        "shape_ids": [frame_id, wheel_id],
        "shapes": shapes,
        "svg": "<svg/>",
    }
    prefix = f"files/{file_id}/pages/{page_id}/"
    members = {
        "manifest.json": {
            "type": "penpot/export-files",
            "version": 1,
            "generatedBy": "penpot/2.20.0",
            "files": [{"id": file_id, "name": state["attempt_id"]}],
            "relations": [],
        },
        f"files/{file_id}.json": {"id": file_id, "name": state["attempt_id"]},
        f"files/{file_id}/pages/{page_id}.json": {"id": page_id, "name": "Page 1", "index": 0},
        **{prefix + shape["id"] + ".json": shape for shape in (root, board, frame, wheel)},
    }
    return state, members


def write_case(output, number, phase, state, members):
    stem = output / f"context-{number}-{phase}"
    stem.with_suffix(".json").write_text(json.dumps(state))
    with zipfile.ZipFile(stem.with_suffix(".penpot"), "w") as archive:
        for name, value in members.items():
            archive.writestr(name, json.dumps(value))


@pytest.fixture
def native_exports(tmp_path):
    for number in range(1, 5):
        for phase in ("initial", "final"):
            write_case(tmp_path, number, phase, *case(number, phase))
    return tmp_path


def test_export_readback_binds_all_eight_projects_to_states_and_frame_only_edit(native_exports):
    records = load_runner().verify_native_exports(native_exports)
    assert len(records) == 8
    for record in records:
        assert record["crc_verified"] and not record["extracted"]
        assert record["semantic_verification"]["contract_version"] == "0.1.0"
        assert record["semantic_verification"]["shape_count"] == 2
        assert record["semantic_verification"]["frame_only_colour_change"] is True
        assert len(record["semantic_verification"]["state_sha256"]) == 64


@pytest.mark.parametrize(
    "change",
    [
        "wrong-file",
        "wrong-page",
        "missing-shape",
        "extra-shape",
        "shape-id",
        "parent",
        "stacking-order",
        "path-command",
        "path-coordinate",
        "path-garbage",
        "geometry",
        "transform",
        "style",
        "stale-frame-colour",
        "duplicate-member",
        "duplicate-json-key",
        "nonfinite-json",
        "rotation-bool",
        "transform-bool",
        "style-bool",
        "manifest-bool",
        "manifest-float",
    ],
)
def test_valid_zip_cannot_hide_a_mismatched_editable_scene(native_exports, change):
    state, members = case(1, "final")
    prefix = f"files/{state['file_id']}/pages/{state['page_id']}/"
    frame_key = prefix + state["frame_id"] + ".json"
    frame = members[frame_key]
    board = members[prefix + state["board_id"] + ".json"]
    if change == "wrong-file":
        members["manifest.json"]["files"][0]["id"] = state["page_id"]
    elif change == "wrong-page":
        members[prefix[:-1] + ".json"]["id"] = state["file_id"]
    elif change == "missing-shape":
        del members[frame_key]
    elif change == "extra-shape":
        members[prefix + state["file_id"] + ".json"] = copy.deepcopy(frame)
    elif change == "shape-id":
        frame["id"] = state["file_id"]
    elif change == "parent":
        frame["parentId"] = ZERO
    elif change == "stacking-order":
        board["shapes"].reverse()
    elif change == "path-command":
        frame["content"] = frame["content"].replace("L", "M")
    elif change == "path-coordinate":
        frame["content"] = frame["content"].replace("40.0", "40.00000000000001", 1)
    elif change == "path-garbage":
        frame["content"] += " UNPARSED"
    elif change == "geometry":
        frame["selrect"]["width"] += 1
    elif change == "transform":
        frame["transform"] = {**IDENTITY, "e": 10}
    elif change == "style":
        frame["strokes"][0]["strokeWidth"] = 11
    elif change == "stale-frame-colour":
        frame["strokes"][0]["strokeColor"] = "#2575c4"
    elif change == "nonfinite-json":
        frame["selrect"]["x"] = float("nan")
    elif change == "rotation-bool":
        frame["rotation"] = False
    elif change == "transform-bool":
        frame["transform"] = {**IDENTITY, "a": True}
    elif change == "style-bool":
        frame["strokes"][0]["strokeOpacity"] = True
    elif change == "manifest-bool":
        members["manifest.json"]["version"] = True
    elif change == "manifest-float":
        members["manifest.json"]["version"] = 1.0
    write_case(native_exports, 1, "final", state, members)
    if change in ("duplicate-member", "duplicate-json-key"):
        archive_path = native_exports / "context-1-final.penpot"
        if change == "duplicate-member":
            with (
                pytest.warns(UserWarning, match="Duplicate name"),
                zipfile.ZipFile(archive_path, "a") as archive,
            ):
                archive.writestr(frame_key, json.dumps(frame))
        else:
            with zipfile.ZipFile(archive_path, "w") as archive:
                for name, value in members.items():
                    raw = json.dumps(value)
                    if name == frame_key:
                        raw = raw[:-1] + ',"id":"' + state["frame_id"] + '"}'
                    archive.writestr(name, raw)
    with pytest.raises(ValueError, match="native project"):
        load_runner().verify_native_exports(native_exports)


@pytest.mark.parametrize("change", ["no-colour-edit", "unrelated-style", "board", "identity"])
def test_matching_snapshot_and_archive_cannot_redefine_the_controlled_edit(native_exports, change):
    state, members = case(1, "initial" if change == "no-colour-edit" else "final")
    prefix = f"files/{state['file_id']}/pages/{state['page_id']}/"
    if change == "unrelated-style":
        state["shapes"][1]["fills"][0]["fillColor"] = "#000000"
        members[prefix + state["shape_ids"][1] + ".json"]["fills"][0]["fillColor"] = "#000000"
    elif change == "board":
        members[prefix + state["board_id"] + ".json"]["name"] += "-changed"
    elif change == "identity":
        state, members = case(2, "final")
    write_case(native_exports, 1, "final", state, members)
    with pytest.raises(ValueError, match="native project"):
        load_runner().verify_native_exports(native_exports)


@pytest.mark.parametrize(
    "content",
    [
        "M,,10.0,,20.0L40,60C20,40,30,50,10,20Z",
        "M10,,20L40,60C20,40,30,50,10,20Z",
        "M10,20,L40,60C20,40,30,50,10,20Z",
        "M10,20L40,60C20,40,30,50,10,20Z,",
        "M10,20L40,60C20,40,30,50,10,20Z".translate(str.maketrans(digits, "٠١٢٣٤٥٦٧٨٩")),
    ],
)
def test_malformed_path_punctuation_cannot_match_the_recorded_commands(native_exports, content):
    for phase in ("initial", "final"):
        state, members = case(1, phase)
        key = f"files/{state['file_id']}/pages/{state['page_id']}/{state['frame_id']}.json"
        members[key]["content"] = content
        write_case(native_exports, 1, phase, state, members)
    with pytest.raises(ValueError, match="native project"):
        load_runner().verify_native_exports(native_exports)


def test_signed_path_numbers_and_exact_decimal_representations_remain_equivalent(native_exports):
    for phase in ("initial", "final"):
        state, members = case(1, phase)
        key = f"files/{state['file_id']}/pages/{state['page_id']}/{state['frame_id']}.json"
        members[key]["content"] = "M+10.0 +2e1L40+60C20+40+30+50+10+20Z"
        write_case(native_exports, 1, phase, state, members)
    assert len(load_runner().verify_native_exports(native_exports)) == 8


@pytest.mark.parametrize("failure", ["missing", "symlink", "too-large"])
def test_export_readback_requires_bounded_regular_snapshot_file(native_exports, failure):
    snapshot = native_exports / "context-4-final.json"
    snapshot.unlink()
    if failure == "symlink":
        snapshot.symlink_to(native_exports / "context-4-initial.json")
    elif failure == "too-large":
        snapshot.write_bytes(b" " * (2 * 1024 * 1024 + 1))
    with pytest.raises(ValueError, match=r"native project.*state"):
        load_runner().verify_native_exports(native_exports)


def test_export_readback_cli_does_not_launch_application_or_change_evidence(
    native_exports, monkeypatch, capsys
):
    runner = load_runner()
    before = {path.name: path.read_bytes() for path in native_exports.iterdir()}

    def unexpected_execution(*args, **kwargs):
        pytest.fail("archive readback must not run commands or start the application")

    monkeypatch.setattr(runner, "execute", unexpected_execution)
    monkeypatch.setattr(sys, "argv", ["run_native.py", "--verify-exports", str(native_exports)])
    assert runner.main() == 0
    receipt = json.loads(capsys.readouterr().out)
    assert receipt["application_replay_executed"] is False
    assert len(receipt["native_exports"]) == 8
    assert before == {path.name: path.read_bytes() for path in native_exports.iterdir()}


def prototype_case():
    original, members = case(1, "initial")
    source, destination = original["board_id"], original["frame_id"]
    file_id, page_id = original["file_id"], original["page_id"]
    prefix = f"files/{file_id}/pages/{page_id}/"
    interaction = {
        "trigger": "after-delay",
        "delay": 600,
        "action": {
            "type": "navigate-to",
            "destination": destination,
            "preserveScrollPosition": False,
            "animation": {"type": "dissolve", "duration": 250, "easing": "linear"},
        },
    }
    boards = []
    for board_id, name, x, colour, interactions in (
        (source, "start", 0, "#2575c4", [interaction]),
        (destination, "end", 400, "#db3545", []),
    ):
        boards.append(
            {
                "id": board_id,
                "name": f"PelicanBench-prototype-{name}",
                "type": "board",
                "x": x,
                "y": 0,
                "width": 320,
                "height": 240,
                "fills": [{"fillColor": colour, "fillOpacity": 1, "fillColorGradient": None}],
                "strokes": [],
                "interactions": interactions,
            }
        )
    state = {
        "schema_version": "0.1.0",
        "condition_id": "penpot-app",
        "attempt_id": "native-prototype-transition",
        "file_id": file_id,
        "page_id": page_id,
        "board_ids": [source, destination],
        "application_version": "2.20.0",
        "application_qualified": False,
        "evidence_kind": "reference-fixture",
        "boards": boards,
    }
    members = {key: value for key, value in members.items() if not key.startswith(prefix)}
    members["manifest.json"]["files"][0]["name"] = state["attempt_id"]
    members[f"files/{file_id}.json"]["name"] = state["attempt_id"]
    members[prefix[:-1] + ".json"]["flows"] = [{"name": "Flow 1", "startingFrame": source}]
    members[prefix + ZERO + ".json"] = {
        **bounds(0, 0, 0.01, 0.01),
        "id": ZERO,
        "pageId": page_id,
        "parentId": ZERO,
        "frameId": ZERO,
        "type": "frame",
        "shapes": [source, destination],
    }
    for board in boards:
        native_interactions = []
        if board["id"] == source:
            native_interactions = [
                {
                    "eventType": "after-delay",
                    "actionType": "navigate",
                    "destination": destination,
                    "positionRelativeTo": None,
                    "preserveScroll": False,
                    "delay": 600,
                    "animation": {"animationType": "dissolve", "duration": 250, "easing": "linear"},
                }
            ]
        members[prefix + board["id"] + ".json"] = {
            **board,
            **bounds(board["x"], 0, 320, 240),
            "type": "frame",
            "pageId": page_id,
            "parentId": ZERO,
            "frameId": ZERO,
            "shapes": [],
            "interactions": native_interactions,
        }
    return state, members


def write_prototype(output, state, members, reopened=None):
    (output / "prototype-initial.json").write_text(json.dumps(state))
    (output / "prototype-reopened.json").write_text(
        json.dumps(state if reopened is None else reopened)
    )
    with zipfile.ZipFile(output / "prototype.penpot", "w") as archive:
        for name, value in members.items():
            archive.writestr(name, json.dumps(value))


def test_prototype_readback_binds_native_interaction_without_playback_or_application_launch(
    tmp_path, monkeypatch, capsys
):
    state, members = prototype_case()
    write_prototype(tmp_path, state, members)
    before = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    runner = load_runner()

    def unexpected_execution(*args, **kwargs):
        pytest.fail("prototype readback must not start the application")

    monkeypatch.setattr(runner, "execute", unexpected_execution)
    monkeypatch.setattr(
        sys, "argv", ["run_native.py", "--verify-prototype-export", str(tmp_path)]
    )
    assert runner.main() == 0
    record = json.loads(capsys.readouterr().out)
    assert record["native_persistence_qualified"] is True
    assert record["playback_qualified"] is False
    assert record["independent_reproduction"] is False
    assert record["application_replay_executed"] is False
    assert record["board_ids"] == state["board_ids"]
    assert record["page"]["flows"][0]["startingFrame"] == state["board_ids"][0]
    assert record["sha256"] == hashlib.sha256(before["prototype.penpot"]).hexdigest()
    for name, digest in record["state_sha256"].items():
        assert digest == hashlib.sha256(before[name]).hexdigest()
    assert before == {path.name: path.read_bytes() for path in tmp_path.iterdir()}


@pytest.mark.parametrize(
    "change",
    [
        "reopened",
        "identity",
        "runtime",
        "api-delay",
        "api-bool",
        "destination",
        "delay",
        "duration",
        "animation",
        "extra-interaction",
        "destination-interaction",
        "geometry",
        "colour",
        "extra-shape",
        "manifest",
        "scroll-bool",
        "matching-redefined-contract",
    ],
)
def test_prototype_readback_rejects_changed_or_redefined_transition(tmp_path, change):
    state, members = prototype_case()
    reopened = copy.deepcopy(state)
    prefix = f"files/{state['file_id']}/pages/{state['page_id']}/"
    source = members[prefix + state["board_ids"][0] + ".json"]
    destination = members[prefix + state["board_ids"][1] + ".json"]
    interaction = source["interactions"][0]
    if change == "reopened":
        reopened["boards"][0]["interactions"] = []
    elif change == "identity":
        state["board_ids"] = [state["board_ids"][0]] * 2
    elif change == "runtime":
        state["application_version"] = "unqualified"
    elif change == "api-delay":
        state["boards"][0]["interactions"][0]["delay"] = 601
    elif change == "api-bool":
        state["boards"][0]["x"] = False
    elif change == "destination":
        interaction["destination"] = state["board_ids"][0]
    elif change == "delay":
        interaction["delay"] = 601
    elif change == "duration":
        interaction["animation"]["duration"] = 251
    elif change == "animation":
        interaction["animation"]["animationType"] = "slide"
    elif change == "extra-interaction":
        source["interactions"].append(copy.deepcopy(interaction))
    elif change == "destination-interaction":
        destination["interactions"] = [copy.deepcopy(interaction)]
    elif change == "geometry":
        source["selrect"]["width"] += 1
    elif change == "colour":
        source["fills"][0]["fillColor"] = "#ffffff"
    elif change == "extra-shape":
        members[prefix + state["file_id"] + ".json"] = copy.deepcopy(source)
    elif change == "manifest":
        members["manifest.json"]["files"][0]["id"] = state["page_id"]
    elif change == "scroll-bool":
        interaction["preserveScroll"] = 0
    elif change == "matching-redefined-contract":
        state["boards"][0]["interactions"][0]["delay"] = interaction["delay"] = 999
    if change != "reopened":
        reopened = copy.deepcopy(state)
    write_prototype(tmp_path, state, members, reopened)
    with pytest.raises(ValueError, match="native project"):
        load_runner().verify_prototype_export(tmp_path)
