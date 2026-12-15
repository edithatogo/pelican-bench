"""Distinguish consequential SVG security and geometry survivors with public behavior."""

from __future__ import annotations

from html import escape

import pytest

from pelicanbench.svg import inspect_svg

pytestmark = pytest.mark.unit


def _gradient_document(reference: str) -> str:
    """Use allowed elements so an unrelated forbidden tag cannot mask a bad URI."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        '<defs><linearGradient id="base-paint">'
        '<stop offset="0" stop-color="#000000"/>'
        '<stop offset="1" stop-color="#ffffff"/>'
        "</linearGradient>"
        f'<linearGradient id="paint" href="{escape(reference, quote=True)}"/>'
        "</defs>"
        '<rect x="10" y="10" width="40" height="40" fill="url(#paint)"/>'
        "</svg>"
    )


@pytest.mark.parametrize(
    "reference",
    [
        pytest.param("http://example.invalid/palette.svg#paint", id="http"),
        pytest.param("https://example.invalid/palette.svg#paint", id="https"),
        pytest.param("file:///synthetic/palette.svg#paint", id="file"),
        pytest.param("ftp://example.invalid/palette.svg#paint", id="ftp"),
        pytest.param("data:image/svg+xml;base64,PHN2Zy8+", id="data"),
        pytest.param("javascript:void(0)", id="javascript"),
        pytest.param("//example.invalid/palette.svg#paint", id="protocol-relative"),
    ],
)
@pytest.mark.parametrize("spelling", ["literal", "uppercase", "padded"])
def test_allowed_gradient_rejects_external_reference(reference: str, spelling: str) -> None:
    if spelling == "uppercase":
        reference = reference.upper()
    elif spelling == "padded":
        reference = f" \t{reference}\n "
    inspection = inspect_svg(_gradient_document(reference))

    assert inspection.features["external_reference_count"] == 1
    assert not inspection.valid
    assert len(inspection.errors) == 1
    assert inspection.errors[0].startswith("external reference is forbidden:")


@pytest.mark.parametrize("reference", ["#base-paint", "  #base-paint  ", "\t#base-paint\n"])
def test_allowed_gradient_accepts_local_fragment(reference: str) -> None:
    inspection = inspect_svg(_gradient_document(reference))

    assert inspection.valid
    assert inspection.errors == ()
    assert inspection.features["external_reference_count"] == 0
    assert inspection.features["visible_shape_count"] == 1


@pytest.mark.parametrize(
    ("cx", "cy", "visible", "off_canvas"),
    [
        pytest.param(20, 30, 1, 0, id="inside"),
        pytest.param(20, 55, 1, 0, id="inside-non-square-height"),
        pytest.param(8, 30, 0, 1, id="left-of-offset"),
        pytest.param(42, 30, 0, 1, id="right-of-width"),
        pytest.param(20, 18, 0, 1, id="above-offset"),
        pytest.param(20, 62, 0, 1, id="below-height"),
    ],
)
def test_offset_non_square_viewbox_classifies_geometry(
    cx: int, cy: int, visible: int, off_canvas: int
) -> None:
    # Deliberately omit width/height: the declared viewBox alone defines the viewport.
    source = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="10 20 30 40">'
        f'<circle cx="{cx}" cy="{cy}" r="1" fill="black"/>'
        "</svg>"
    )
    inspection = inspect_svg(source)

    assert inspection.valid
    assert inspection.errors == ()
    assert inspection.features["visible_shape_count"] == visible
    assert inspection.features["off_canvas_shape_count"] == off_canvas
