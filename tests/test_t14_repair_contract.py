"""T14 checks use public pairs or synthetic shapes, never the frozen study sample."""

from __future__ import annotations

from pathlib import Path

import pytest

from pelicanbench.io import read_json
from pelicanbench.models import BenchmarkTask
from pelicanbench.render import SVGRenderError, render_svg
from pelicanbench.repair import (
    RenderRepairScore,
    RepairRequirement,
    score_repair,
    score_repair_render,
)
from pelicanbench.svg import SVGSecurityError


@pytest.mark.parametrize("invalid_side", [0, 1], ids=["before", "after"])
def test_declared_repair_rejects_malformed_pair_input(
    heritage: BenchmarkTask, valid_svg: str, invalid_side: int
) -> None:
    pair = [valid_svg, valid_svg]
    pair[invalid_side] = "<svg><g></svg>"
    requirement = RepairRequirement("missing-pouch", "Restore pouch", ("pouch",), ("bill",))
    with pytest.raises(SVGSecurityError, match="XML parse failure"):
        score_repair(heritage, pair[0], pair[1], [requirement])


@pytest.mark.parametrize(
    ("pair_index", "before_score", "preservation"),
    [(0, 37 / 120, 5 / 6), (1, 43 / 120, 1.0)],
)
def test_public_repair_pairs_preserve_declared_scores_and_replay(
    root: Path,
    heritage: BenchmarkTask,
    pair_index: int,
    before_score: float,
    preservation: float,
) -> None:
    item = read_json(root / "benchmark/fixtures/repair/tasks.json")[pair_index]
    before = (root / item["before"]).read_text()
    after = (root / item["after_reference"]).read_text()
    requirements = [RepairRequirement(**value) for value in item["requirements"]]
    score = score_repair(heritage, before, after, iter(requirements))
    assert score.method == "declared-artifact-repair-v2"
    assert score.before_score == pytest.approx(before_score)
    assert score.after_score == 1.0
    assert score.improvement == pytest.approx(1 - before_score)
    assert score.repaired_fraction == 1.0
    assert score.preservation_fraction == pytest.approx(preservation)
    assert score.new_defects == ()
    render_score = score_repair_render(before, after)
    assert render_score.method == "render-repair-v1"
    assert render_score == score_repair_render(before, after)


def test_declared_repair_attributes_only_new_targets_and_existing_losses(
    heritage: BenchmarkTask,
) -> None:
    before = '<svg xmlns="http://www.w3.org/2000/svg"><g data-role="wheel bill"/></svg>'
    after = before.replace("wheel bill", "wheel pouch")
    requirements = [
        RepairRequirement("already-correct", "Retain wheel", ("wheel",), ("bill",)),
        RepairRequirement("missing-pouch", "Add pouch", ("pouch",), ("bill",)),
        RepairRequirement("still-missing", "Add foot", ("foot",), ("wing",)),
    ]
    score = score_repair(heritage, before, after, requirements)
    assert score.repaired_fraction == pytest.approx(1 / 3)
    assert score.preservation_fraction == 0
    # Repeated requirements deduplicate the loss; an already absent wing is not a new loss.
    assert score.new_defects == ("lost:bill",)
    unchanged = score_repair(heritage, before, before, requirements)
    assert unchanged.repaired_fraction == 0
    assert unchanged.improvement == 0
    assert unchanged.new_defects == ()


def test_render_repair_accounts_for_preservation_additions_and_locality() -> None:
    original = '<rect id="original" data-role="animal" x="8" y="8" width="8" height="8"/>'
    addition = '<rect x="24" y="8" width="8" height="8"/>'
    before = f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">{original}</svg>'
    after = before.replace("</svg>", f"{addition}</svg>")
    expected = RenderRepairScore(
        size=64,
        diff_pixel_fraction=1 / 64,
        preserved_pixel_fraction=63 / 64,
        foreground_retention_fraction=1.0,
        added_ink_fraction=1 / 64,
        introduced_components=1,
        renders_match=False,
    )
    assert score_repair_render(before, after, size=64) == expected
    relabelled = after.replace('id="original" data-role="animal"', 'id="other" data-role="pouch"')
    assert score_repair_render(before, relabelled, size=64) == expected
    removed = score_repair_render(before, after.replace(original, ""), size=64)
    assert removed.foreground_retention_fraction == 0
    assert removed.diff_pixel_fraction == 1 / 32
    dispersed = after.replace("</svg>", '<rect x="48" y="48" width="8" height="8"/></svg>')
    extra = score_repair_render(before, dispersed, size=64)
    assert extra.foreground_retention_fraction == 1
    assert extra.added_ink_fraction == 1 / 32
    assert extra.introduced_components == 2
    assert extra.edit_locality < expected.edit_locality


def test_historical_render_match_means_foreground_mask_equality() -> None:
    before = '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="8" height="8" fill="black"/></svg>'
    after = before.replace('fill="black"', 'fill="red"')
    assert render_svg(before, size=64).render_hash != render_svg(after, size=64).render_hash
    # Preserve the existing method's ceiling: colour-only changes need human assessment.
    assert score_repair_render(before, after, size=64).renders_match


@pytest.mark.parametrize("invalid_side", [0, 1], ids=["before", "after"])
def test_render_repair_rejects_malformed_pair_input(valid_svg: str, invalid_side: int) -> None:
    pair = [valid_svg, valid_svg]
    pair[invalid_side] = "<svg><g></svg>"
    with pytest.raises(SVGRenderError, match="XML parse failure"):
        score_repair_render(pair[0], pair[1])


@pytest.mark.parametrize("size", [31, 4097])
def test_render_repair_retains_canvas_bounds(valid_svg: str, size: int) -> None:
    with pytest.raises(ValueError, match="render size must be within"):
        score_repair_render(valid_svg, valid_svg, size=size)
