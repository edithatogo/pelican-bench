from __future__ import annotations

import runpy
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("ancestor", ["ordinary", "artifacts", "build"])
def test_source_inventory_is_independent_of_checkout_ancestors(
    root: Path, tmp_path: Path, ancestor: str
) -> None:
    iterate = runpy.run_path(str(root / "scripts/static_audit.py"))["_iter_files"]
    project = tmp_path / ancestor / "checkout"
    expected = {"src/example.py", "tests/test_example.py", "scripts/check.py"}
    generated = {
        f"src/package/{directory}/generated.py"
        for directory in (
            ".git",
            ".venv",
            "venv",
            "dist",
            "build",
            "artifacts",
            "runs",
            "site",
        )
    }
    for relative in expected | generated:
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("value = 1\n", encoding="utf-8")

    inventory = {path.relative_to(project).as_posix() for path in iterate(project)}
    assert inventory == expected
