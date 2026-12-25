"""Benign functional checks; fixtures do not establish empirical score validity."""

from __future__ import annotations

from io import BytesIO
from types import SimpleNamespace

import pytest
from PIL import Image

import pelicanbench.render_bridge as bridge
from pelicanbench.render import render_svg
from pelicanbench.svg import inspect_svg

pytestmark = pytest.mark.unit

SVG_OPEN = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 96">'


def test_path_character_budget_is_cumulative_and_inclusive() -> None:
    paths = ("M0 0 L10 10", "M2 2 L12 12")
    source = SVG_OPEN + "".join(f'<path d="{path}"/>' for path in paths) + "</svg>"
    total = sum(len(path) for path in paths)

    accepted = inspect_svg(source, max_path_characters=total)
    rejected = inspect_svg(source, max_path_characters=total - 1)

    assert accepted.valid
    assert accepted.canonical_hash is not None
    assert accepted.features["path_characters"] == total
    assert rejected.features["path_characters"] == total
    assert not rejected.valid
    assert rejected.canonical_hash is None
    assert rejected.errors == (f"path data limit exceeded ({total} > {total - 1})",)


@pytest.mark.parametrize(
    ("opening", "closing", "groups"),
    [
        ('<g transform="translate(20 20) scale(2)">', "</g>", 1),
        ('<g transform="matrix(2 0 0 2 20 20)">', "</g>", 1),
        ('<g transform="translate(20 20)"><g transform="scale(2)">', "</g></g>", 2),
    ],
)
def test_supported_transforms_preserve_geometry_and_pixels(
    opening: str, closing: str, groups: int
) -> None:
    plain = (
        SVG_OPEN
        + '<circle cx="40" cy="40" r="8"/>'
        + '<circle cx="80" cy="40" r="8"/>'
        + '<circle cx="220" cy="40" r="8"/></svg>'
    )
    transformed = (
        SVG_OPEN
        + opening
        + '<circle cx="10" cy="10" r="4"/>'
        + '<circle cx="30" cy="10" r="4"/>'
        + '<circle cx="100" cy="10" r="4"/>'
        + closing
        + "</svg>"
    )
    original = inspect_svg(plain)
    equivalent = inspect_svg(transformed)

    assert original.valid and equivalent.valid
    for name, expected in {
        "visible_shape_count": 2,
        "hidden_shape_count": 1,
        "off_canvas_shape_count": 1,
        "visible_circle_or_ellipse_count": 2,
        "wheel_candidate_count": 2,
        "wheel_pair_score": 1.0,
    }.items():
        assert original.features[name] == equivalent.features[name] == expected
    assert render_svg(plain, size=64).render_hash == render_svg(transformed, size=64).render_hash
    # Geometry and pixels agree; source grouping intentionally remains a separate
    # vector-quality input. Wheel candidates are diagnostics, not semantic evidence.
    assert original.features["group_count"] == 0
    assert equivalent.features["group_count"] == groups
    assert original.canonical_hash != equivalent.canonical_hash


def test_renderer_bridge_reports_analytical_nonzero_pixel_differences(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = SVG_OPEN + "</svg>"
    canonical = render_svg(source, size=32)
    altered = Image.new("RGBA", (32, 32), "white")
    altered.putpixel((0, 0), (247, 255, 255, 255))  # Exactly eight is not differing.
    altered.putpixel((1, 0), (246, 255, 255, 255))
    altered.putpixel((2, 0), (0, 255, 255, 255))
    buffer = BytesIO()
    altered.save(buffer, format="PNG")
    monkeypatch.setattr(bridge, "render_with_inkscape", lambda *args, **kwargs: buffer.getvalue())

    result = bridge.compare_renderers(source, size=32)

    assert result.mean_absolute_error == pytest.approx((8 + 9 + 255) / (32 * 32 * 4 * 255))
    assert result.differing_pixel_fraction == pytest.approx(2 / (32 * 32))
    assert result.maximum_channel_error == 1.0
    assert result.canonical_hash == canonical.render_hash
    assert result.bridge_hash != result.canonical_hash
    assert (result.width, result.height) == (32, 32)
    assert not result.materially_different


@pytest.mark.parametrize(
    ("mean_error", "differing_fraction", "material"),
    [(0.02, 0.02, False), (0.020001, 0.0, True), (0.0, 0.020001, True)],
)
def test_renderer_bridge_materiality_boundary_is_strict(
    mean_error: float, differing_fraction: float, material: bool
) -> None:
    result = bridge.RendererBridgeResult(
        canonical_renderer="synthetic-reference",
        bridge_renderer="synthetic-comparison",
        canonical_hash="reference",
        bridge_hash="comparison",
        mean_absolute_error=mean_error,
        differing_pixel_fraction=differing_fraction,
        maximum_channel_error=1.0,
        width=32,
        height=32,
    )

    assert result.materially_different is material


@pytest.mark.parametrize(
    ("export_size", "expected_size", "offset"),
    [((64, 32), (64, 32), (0, 16)), ((64, 128), (32, 64), (16, 0))],
)
def test_bridge_canvas_preserves_aspect_ratio_and_opaque_white_margins(
    monkeypatch: pytest.MonkeyPatch,
    export_size: tuple[int, int],
    expected_size: tuple[int, int],
    offset: tuple[int, int],
) -> None:
    # A simulated CLI image checks composition mechanics, not installed-renderer conformance.
    monkeypatch.setattr(bridge.shutil, "which", lambda name: "/fixture/inkscape")

    def successful(command: list[str], **kwargs: object) -> SimpleNamespace:
        output = next(
            value.split("=", 1)[1] for value in command if value.startswith("--export-filename=")
        )
        Image.new("RGBA", export_size, (0, 0, 0, 128)).save(output)
        return SimpleNamespace(returncode=0, stderr=b"")

    monkeypatch.setattr(bridge.subprocess, "run", successful)
    png = bridge.render_with_inkscape(SVG_OPEN + "</svg>", size=64)
    expected = Image.new("RGBA", (64, 64), "white")
    expected.paste(Image.new("RGBA", expected_size, (127, 127, 127, 255)), offset)

    with Image.open(BytesIO(png)) as actual:
        assert actual.size == (64, 64)
        assert actual.mode == "RGBA"
        assert actual.tobytes() == expected.tobytes()
