from pathlib import Path

import pytest

from pelicanbench.validation import _validate_renovate_authority

CALLER = """name: Renovate
on:
  pull_request:
    paths: [renovate.json, .github/workflows/renovate.yml]
  push:
    branches: [main]
    paths: [renovate.json, .github/workflows/renovate.yml]
  workflow_dispatch:
permissions:
  contents: read
jobs:
  renovate:
    uses: edithatogo/renovate-config/.github/workflows/validate.yml@aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
    with:
      config-path: renovate.json
"""


def _write_caller(root: Path, text: str) -> None:
    path = root / ".github/workflows/renovate.yml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_read_only_pinned_caller(tmp_path: Path) -> None:
    _write_caller(tmp_path, CALLER)
    assert not _validate_renovate_authority(tmp_path)


@pytest.mark.parametrize(
    "caller",
    [
        CALLER.replace("contents: read", "contents: write"),
        CALLER.replace("@" + "a" * 40, "@main"),
        CALLER.replace("workflow_dispatch:", "schedule: []"),
        CALLER + "  writer:\n    runs-on: ubuntu-latest\n",
        CALLER + "    secrets: inherit\n",
        CALLER.replace("config-path: renovate.json", "config-path: other.json"),
        "name: Renovate\n# renovatebot/github-action@sha\n",
    ],
)
def test_noncanonical_caller_is_rejected(tmp_path: Path, caller: str) -> None:
    _write_caller(tmp_path, caller)
    assert {f.code for f in _validate_renovate_authority(tmp_path)} == {"renovate-caller-unsafe"}


def test_competing_dependabot_config_is_rejected(tmp_path: Path) -> None:
    _write_caller(tmp_path, CALLER)
    (tmp_path / ".github/dependabot.yml").write_text("version: 2\n", encoding="utf-8")
    assert {f.code for f in _validate_renovate_authority(tmp_path)} == {
        "renovate-competing-updater"
    }
