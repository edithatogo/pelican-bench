"""Generated safety and state invariants across the untrusted SVG boundary."""

from __future__ import annotations

from copy import deepcopy
from html import escape

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from pelicanbench.canvas import CanvasEnvironment
from pelicanbench.svg import inspect_svg

pytestmark = pytest.mark.property

COORDINATE = st.integers(min_value=0, max_value=400)
SVG_OPEN = '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="480">'


@settings(derandomize=True)
@given(
    event=st.sampled_from(("onload", "onclick", "onfocus", "onmouseover")),
    uppercase=st.lists(st.booleans(), min_size=11, max_size=11),
)
def test_event_attributes_are_rejected_for_generated_case_variants(
    event: str, uppercase: list[bool]
) -> None:
    attribute = "".join(
        character.upper() if flag else character
        for character, flag in zip(event, uppercase, strict=False)
    )
    result = inspect_svg(f'{SVG_OPEN}<rect width="10" height="10" {attribute}="void(0)"/></svg>')
    assert not result.valid
    assert result.canonical_hash is None
    assert result.features["event_attribute_count"] == 1


@settings(derandomize=True)
@given(
    scheme=st.sampled_from(("http:", "https:", "file:", "ftp:", "data:", "javascript:", "//")),
    padding=st.text(alphabet=" \t\n", max_size=5),
    upper=st.booleans(),
)
def test_external_references_fail_closed_with_generated_padding(
    scheme: str, padding: str, upper: bool
) -> None:
    reference = (scheme.upper() if upper else scheme) + "example.invalid/resource"
    result = inspect_svg(
        f'{SVG_OPEN}<rect width="10" height="10" href="{padding}{reference}{padding}"/></svg>'
    )
    assert not result.valid
    assert result.canonical_hash is None
    assert result.features["external_reference_count"] == 1


@settings(derandomize=True)
@given(text=st.text(alphabet="abcéλ鳥", min_size=1, max_size=150))
def test_utf8_resource_limit_is_measured_in_bytes(text: str) -> None:
    source = f"{SVG_OPEN}<desc>{text}</desc></svg>"
    length = len(source.encode("utf-8"))
    assert inspect_svg(source, max_bytes=length).valid
    rejected = inspect_svg(source, max_bytes=length - 1)
    assert not rejected.valid
    assert rejected.canonical_hash is None
    assert any("byte limit" in message for message in rejected.errors)


@settings(derandomize=True)
@given(count=st.integers(min_value=1, max_value=64))
def test_element_resource_limit_includes_the_root(count: int) -> None:
    source = SVG_OPEN + '<rect width="1" height="1"/>' * count + "</svg>"
    assert inspect_svg(source, max_elements=count + 1).valid
    rejected = inspect_svg(source, max_elements=count)
    assert not rejected.valid
    assert rejected.canonical_hash is None
    assert any("element limit" in message for message in rejected.errors)


@settings(derandomize=True)
@given(x=COORDINATE, y=COORDINATE, order=st.permutations(("x", "y", "width", "height", "fill")))
def test_svg_canonical_identity_is_attribute_order_invariant(
    x: int, y: int, order: list[str]
) -> None:
    values = {"x": str(x), "y": str(y), "width": "10", "height": "12", "fill": "black"}

    def inspect(names: list[str]):
        attributes = " ".join(f'{key}="{values[key]}"' for key in names)
        return inspect_svg(f"{SVG_OPEN}<rect {attributes}/></svg>")

    original = inspect(list(values))
    permuted = inspect(list(order))
    assert original.valid and permuted.valid
    assert original.canonical_hash == permuted.canonical_hash
    assert original.features == permuted.features


@settings(derandomize=True)
@given(points=st.lists(st.tuples(COORDINATE, COORDINATE), min_size=1, max_size=20))
def test_generated_canvas_actions_round_trip_through_undo(points: list[tuple[int, int]]) -> None:
    canvas = CanvasEnvironment()
    for index, (x, y) in enumerate(points):
        canvas.step(
            {
                "type": "add",
                "id": f"shape-{index}",
                "element": {
                    "tag": "circle",
                    "attributes": {"cx": x, "cy": y, "r": 4},
                },
            }
        )
    before = canvas.state()
    source = canvas.to_svg()
    canvas.step({"type": "delete", "id": f"shape-{len(points) - 1}"})
    restored = canvas.step({"type": "undo"})
    assert restored["elements"] == before["elements"]
    assert restored["state_hash"] == before["state_hash"]
    assert canvas.to_svg() == source
    assert inspect_svg(source).valid


@settings(derandomize=True)
@given(x=COORDINATE, y=COORDINATE, attribute=st.sampled_from(("onload", "onclick", "href", "src")))
def test_rejected_canvas_updates_leave_state_history_and_events_unchanged(
    x: int, y: int, attribute: str
) -> None:
    canvas = CanvasEnvironment()
    canvas.step(
        {
            "type": "add",
            "id": "shape",
            "element": {
                "tag": "circle",
                "attributes": {"cx": x, "cy": y, "r": 4},
            },
        }
    )
    before = canvas.state()
    history = deepcopy(canvas.history)
    events = deepcopy(canvas.events)
    with pytest.raises(ValueError):
        canvas.step(
            {
                "type": "update",
                "id": "shape",
                "changes": {
                    "attributes": {"cx": x + 1, attribute: "https://example.invalid/"},
                },
            }
        )
    assert canvas.state() == before
    assert canvas.history == history
    assert canvas.events == events


@settings(derandomize=True)
@given(label=st.text(alphabet="abc012 <>&\"'", min_size=1, max_size=50))
def test_canvas_serialization_escapes_generated_labels(label: str) -> None:
    canvas = CanvasEnvironment()
    canvas.step(
        {
            "type": "add",
            "id": label,
            "element": {
                "tag": "circle",
                "attributes": {"cx": 20, "cy": 20, "r": 4},
            },
        }
    )
    source = canvas.to_svg()
    assert f'id="{escape(label, quote=True)}"' in source
    assert inspect_svg(source).valid
