import json
from pathlib import Path

import pytest

from pelicanbench.validation import _validate_quality_configuration, _validate_renovate_authority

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
BOUNDED_CALLER = CALLER.replace(
    "jobs:\n",
    "concurrency:\n  group: renovate-validation-${{ github.ref }}\n"
    "  cancel-in-progress: true\njobs:\n",
)


def _write_caller(root: Path, text: str) -> None:
    path = root / ".github/workflows/renovate.yml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.mark.parametrize("caller", [CALLER, BOUNDED_CALLER])
def test_read_only_pinned_caller(tmp_path: Path, caller: str) -> None:
    _write_caller(tmp_path, caller)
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
        BOUNDED_CALLER.replace("contents: read", "contents: write"),
        BOUNDED_CALLER + "    secrets: inherit\n",
        BOUNDED_CALLER.replace(
            "renovate-validation-${{ github.ref }}", "release-${{ github.ref }}"
        ),
        BOUNDED_CALLER.replace("cancel-in-progress: true", "cancel-in-progress: false"),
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


def test_python_compatibility_range_is_exempt_from_dependency_pinning(root: Path) -> None:
    config = json.loads((root / "renovate.json").read_text(encoding="utf-8"))
    matches = [
        rule
        for rule in config["packageRules"]
        if "pep621" in rule.get("matchManagers", [])
        and "requires-python" in rule.get("matchDepTypes", [])
    ]
    assert matches, "requires-python needs an explicit compatibility-policy exception"
    assert matches[-1]["enabled"] is False


@pytest.mark.parametrize("dashboard", [True, {"enabled": True}])
def test_renovate_dashboard_schema_migration_preserves_enabled_gate(
    tmp_path: Path, dashboard
) -> None:
    (tmp_path / "renovate.json").write_text(
        json.dumps({"enabled": True, "dependencyDashboard": dashboard})
    )
    assert not any(
        item.code == "renovate-disabled" for item in _validate_quality_configuration(tmp_path)
    )


@pytest.mark.parametrize(
    "dashboard", [False, None, "true", {}, {"enabled": False}, {"enabled": "true"}]
)
def test_dashboard_missing_or_nonboolean_enablement_is_rejected(tmp_path: Path, dashboard) -> None:
    (tmp_path / "renovate.json").write_text(
        json.dumps(
            {
                "enabled": True,
                "extends": [":dependencyDashboard"],
                "dependencyDashboard": dashboard,
            }
        )
    )
    assert any(
        item.code == "renovate-disabled" for item in _validate_quality_configuration(tmp_path)
    )


@pytest.mark.parametrize(
    ("presets", "enabled"),
    [
        ([":dependencyDashboard"], True),
        ([":disableDependencyDashboard", ":dependencyDashboard"], True),
        ([":dependencyDashboard", ":disableDependencyDashboard"], False),
        ([":dependencyDashboard", "unknown:preset"], False),
        ([], False),
        (":dependencyDashboard", False),
        ({":dependencyDashboard": True}, False),
        ([None, ":dependencyDashboard"], False),
    ],
)
def test_dashboard_preset_must_be_well_formed_and_last(
    tmp_path: Path, presets, enabled: bool
) -> None:
    (tmp_path / "renovate.json").write_text(json.dumps({"enabled": True, "extends": presets}))
    rejected = any(
        item.code == "renovate-disabled" for item in _validate_quality_configuration(tmp_path)
    )
    assert rejected is not enabled


@pytest.mark.parametrize(
    "ignored_presets", [[":dependencyDashboard"], ":dependencyDashboard", [None], None]
)
def test_ignored_or_malformed_dashboard_preset_cannot_enable_dashboard(
    tmp_path: Path, ignored_presets
) -> None:
    (tmp_path / "renovate.json").write_text(
        json.dumps(
            {
                "enabled": True,
                "extends": [":dependencyDashboard"],
                "ignorePresets": ignored_presets,
            }
        )
    )
    assert any(
        item.code == "renovate-disabled" for item in _validate_quality_configuration(tmp_path)
    )
