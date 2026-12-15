"""Keep the trusted scanner action and archive provider on one reviewed revision."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_archive_provider_matches_shared_action_revision():
    workflow = (ROOT / ".github/workflows/privacy-secrets.yml").read_text()
    action = re.findall(
        r"repository-standards/\.github/actions/privacy-secrets@([a-f0-9]{40})\b", workflow
    )
    provider = re.findall(r"PRIVACY_PROVIDER_REVISION: ([a-f0-9]{40})\b", workflow)
    assert len(action) == len(provider) == 1
    assert action == provider


def test_archive_lane_keeps_explicit_base_and_existing_trusted_runtime():
    workflow = (ROOT / ".github/workflows/privacy-secrets.yml").read_text()
    lane = workflow.split("- name: Scan changed text evidence archives", 1)[1].split(
        "- name: Retain archive coverage receipt", 1
    )[0]
    assert "github.event.pull_request.base.sha" in lane
    assert "github.event.merge_group.base_sha" in lane
    assert "github.event.before" in lane
    assert '--base "$ARCHIVE_BASE" --head HEAD' in lane
    assert '--python "$RUNNER_TEMP/privacy-guard/venv/bin/python"' in lane
    assert '--gitleaks "$RUNNER_TEMP/privacy-guard/bin/gitleaks"' in lane
    assert '"$ARCHIVE_BASE" == 0000000000000000000000000000000000000000' in lane
    assert "continue-on-error" not in lane
    assert "|| true" not in lane
