"""Rejected multi-element actions must preserve the complete canvas state."""

from copy import deepcopy

import pytest

from pelicanbench.canvas import CanvasEnvironment
from pelicanbench.environments import PelicanCanvasOpenEnv

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("action_type", ["group", "ungroup"])
@pytest.mark.parametrize("missing_index", [0, 1, 2])
def test_invalid_grouping_is_atomic_across_state_history_and_events(action_type, missing_index):
    canvas = CanvasEnvironment()
    environment = PelicanCanvasOpenEnv(canvas)
    for name in ("wheel", "frame"):
        environment.step(
            {"type": "add", "id": name, "element": {"tag": "circle", "attributes": {"r": 10}}}
        )
    environment.step({"type": "group", "ids": ["wheel", "frame"], "group": "original"})
    environment.step({"type": "checkpoint", "id": "original"})
    before = deepcopy(canvas)
    ids = ["wheel", "frame"]
    ids.insert(missing_index, "missing")

    result = environment.step({"type": action_type, "ids": ids, "group": "changed"})

    assert result["error"] == "KeyError: 'missing'"
    assert result["reward"] < 0
    assert canvas == before
    assert result["observation"] == before.state()
    # The failed action neither changes the current state nor adds an undo frame.
    environment.step({"type": "undo"})
    expected = deepcopy(before)
    expected.step({"type": "undo"})
    assert canvas == expected
