from __future__ import annotations

from itertools import starmap

import pytest

from pelicanbench import simulation
from pelicanbench.simulation import (
    FaultInjection,
    assert_deterministic_replay,
    run_canvas_simulation,
)
from pelicanbench.trajectory import MAX_TRAJECTORY_EVENTS

pytestmark = pytest.mark.dst

ACTIONS = [
    {
        "type": "add",
        "id": "wheel",
        "element": {"tag": "circle", "attributes": {"cx": 10, "cy": 10, "r": 5}},
    },
    {"type": "checkpoint", "id": "first"},
]


def test_replay_is_byte_deterministic(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(simulation, "MAX_TRAJECTORY_EVENTS", len(ACTIONS))
    receipt = assert_deterministic_replay(
        iter(ACTIONS),
        seed=17,
        faults=starmap(FaultInjection, enumerate(ACTIONS)),
    )
    assert receipt.error_count == 0
    assert (
        receipt.receipt_hash
        == "sha256:06a2c53bd641f3bd85fd76c01d0cdddbd65827935e68519559e360a58a7a5955"
    )


def test_fault_injection_is_recorded_without_hidden_mutation() -> None:
    fault = FaultInjection(0, {"type": "delete", "id": "missing"})
    first = run_canvas_simulation(ACTIONS, seed=17, faults=[fault])
    second = run_canvas_simulation(ACTIONS, seed=17, faults=[fault])
    assert first == second
    assert first.error_count == 1
    assert first.steps[0].requested_action != first.steps[0].executed_action
    assert (
        first.receipt_hash
        == "sha256:087a097524be4bc40b847ac7378b06bea1b0431d61b61e7a0d1134bc974355de"
    )


def test_duplicate_fault_indices_are_rejected() -> None:
    with pytest.raises(ValueError, match="duplicate fault"):
        run_canvas_simulation([], faults=[FaultInjection(0, {}), FaultInjection(0, {})])


@pytest.mark.parametrize("replay", [run_canvas_simulation, assert_deterministic_replay])
def test_generator_actions_are_snapshotted(replay) -> None:
    action = {
        "type": "add",
        "id": "first",
        "element": {"tag": "circle", "attributes": {"r": 1}},
    }

    def actions():
        for radius, name in enumerate(("first", "second"), 1):
            action["id"] = name
            action["element"]["attributes"]["r"] = radius
            yield action

    expected = [
        {"type": "add", "id": name, "element": {"tag": "circle", "attributes": {"r": radius}}}
        for radius, name in enumerate(("first", "second"), 1)
    ]
    assert replay(actions()) == run_canvas_simulation(expected)


@pytest.mark.parametrize("replay", [run_canvas_simulation, assert_deterministic_replay])
def test_generator_fault_replacements_are_snapshotted(replay) -> None:
    replacement = {
        "type": "add",
        "id": "first",
        "element": {"tag": "circle", "attributes": {"r": 1}},
    }

    def faults():
        for index, name in enumerate(("first", "second")):
            replacement["id"] = name
            replacement["element"]["attributes"]["r"] = index + 1
            yield FaultInjection(index, replacement)

    expected = [
        FaultInjection(
            index,
            {
                "type": "add",
                "id": name,
                "element": {"tag": "circle", "attributes": {"r": index + 1}},
            },
        )
        for index, name in enumerate(("first", "second"))
    ]
    assert replay(ACTIONS, faults=faults()) == run_canvas_simulation(ACTIONS, faults=expected)


@pytest.mark.parametrize("replay", [run_canvas_simulation, assert_deterministic_replay])
@pytest.mark.parametrize("actions", [[], ACTIONS])
def test_unused_fault_is_rejected(replay, actions) -> None:
    with pytest.raises(ValueError, match=r"fault index.*action sequence"):
        replay(actions, faults=[FaultInjection(len(actions), {})])


@pytest.mark.parametrize("replay", [run_canvas_simulation, assert_deterministic_replay])
@pytest.mark.parametrize("index", [False, True, 0.0, "0", None])
def test_fault_index_must_be_an_integer(replay, index) -> None:
    with pytest.raises(ValueError, match="fault index"):
        replay(ACTIONS, faults=[FaultInjection(index, {})])


@pytest.mark.parametrize("replay", [run_canvas_simulation, assert_deterministic_replay])
@pytest.mark.parametrize("stream", ["actions", "faults"])
def test_simulation_consumes_only_bounded_input(replay, stream) -> None:
    consumed = 0

    def inputs():
        nonlocal consumed
        for index in range(MAX_TRAJECTORY_EVENTS + 1):
            consumed += 1
            yield (
                {"type": "checkpoint", "id": "bounded"}
                if stream == "actions"
                else FaultInjection(index, {})
            )
        raise AssertionError("simulation consumed beyond its rejection boundary")

    with pytest.raises(ValueError, match="exceeds 10,000"):
        if stream == "actions":
            replay(inputs())
        else:
            replay([], faults=inputs())
    assert consumed == MAX_TRAJECTORY_EVENTS + 1
