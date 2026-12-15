from __future__ import annotations

import runpy
from pathlib import Path

import pytest
from PIL import Image, ImageStat

from pelicanbench.io import file_hash, read_json
from pelicanbench.svg import assert_safe_svg


def test_cycling_svgs_are_safe_repeatable_distinct_and_preserve_heritage(
    root: Path, tmp_path: Path
) -> None:
    fixture = root / "benchmark/fixtures/svg/pelican-bicycle-valid.svg"
    before = file_hash(fixture)
    module = runpy.run_path(str(root / "scripts/build_cycling_svg_fixtures.py"))
    output = tmp_path / "svg"
    module["build"](output)
    hashes: set[str] = set()
    for scenario in module["SCENARIOS"]:
        bundle = output / scenario
        source = (bundle / "scene.svg").read_text()
        assert source == module["context_svg"](scenario)
        assert assert_safe_svg(source).valid
        assert 'id="setting"' in source and 'id="rider"' in source
        hashes.add(file_hash(bundle / "scene.svg"))
        metadata = read_json(bundle / "fixture-metadata.json")
        assert metadata["scenario_id"] == scenario
        assert not metadata["empirical_claim_permitted"]
        assert metadata["runtime"]["rider_source_sha256"] == before
        with Image.open(bundle / "preview.png") as image:
            assert image.size == (512, 512)
            assert max(ImageStat.Stat(image.convert("RGB")).stddev) > 10
    assert len(hashes) == 4
    assert file_hash(fixture) == before
    with pytest.raises(ValueError, match="fresh directory"):
        module["build"](output)
    with pytest.raises(ValueError, match="unknown cycling scenario"):
        module["context_svg"]("roubaix")
