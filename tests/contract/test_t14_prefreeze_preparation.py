from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import pytest


def _validator():
    script = Path(__file__).resolve().parents[2] / "scripts/validate_t14_prefreeze_preparation.py"
    spec = importlib.util.spec_from_file_location("validate_t14_prefreeze_preparation", script)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_prefreeze_preparation_is_bound_and_fail_closed() -> None:
    assert _validator().main() == 0


@pytest.mark.parametrize("mutation", ["input", "case", "authority", "bridge", "historical"])
def test_current_conformance_cannot_rewrite_or_bypass_frozen_evidence(
    tmp_path: Path, mutation: str
) -> None:
    module = _validator()
    for relative in (
        "benchmark/evidence/advisory/t14",
        "benchmark/toolchains",
        "benchmark/fixtures/repair/candidate",
        "benchmark/fixtures/svg",
        "src/pelicanbench/render.py",
        "pyproject.toml",
        "uv.lock",
    ):
        source = module.ROOT / relative
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, destination)
        else:
            shutil.copy2(source, destination)
    module.ROOT = tmp_path
    module.ADVISORY = tmp_path / "benchmark/evidence/advisory/t14"
    receipt = tmp_path / "benchmark/toolchains/renderer-current.json"
    current = json.loads(receipt.read_text())
    if mutation == "input":
        (tmp_path / "uv.lock").write_text("changed dependency contract\n")
    elif mutation == "case":
        current["cases"][0]["observed_render_hash"] = "sha256:" + "0" * 64
    elif mutation == "authority":
        current["authority_effect"]["empirical_promotion"] = True
    elif mutation == "bridge":
        current["renderer_bridge"]["mean_absolute_error"] = 0.5
    else:
        (module.ADVISORY / "renderer-toolchain-lock.json").write_text("{}")
    receipt.write_text(json.dumps(current))
    with pytest.raises((ValueError, KeyError)):
        module.main()
