from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from pelicanbench.source_rights import audit_sourced_artifacts

pytestmark = pytest.mark.property


@settings(derandomize=True)
@given(
    source_id=st.text(min_size=1, max_size=64),
    rights_status=st.text(max_size=64).filter(
        lambda value: not value.startswith("project-original")
    ),
)
def test_arbitrary_unregistered_sources_fail_closed(source_id: str, rights_status: str) -> None:
    # Each generated example owns its temporary repository; no fixture state leaks.
    with tempfile.TemporaryDirectory(prefix="pelican-rights-property-") as directory:
        project = Path(directory)
        fixtures = project / "data/fixtures"
        sources = project / "data/sources"
        fixtures.mkdir(parents=True, exist_ok=True)
        sources.mkdir(parents=True, exist_ok=True)
        (sources / "rights-ledger.json").write_text(
            '{"schema_version":"1.0.0","decisions":[]}\n', encoding="utf-8"
        )
        (fixtures / "case.jsonl").write_text(
            json.dumps({"source_id": source_id, "rights_status": rights_status}) + "\n",
            encoding="utf-8",
        )
        report = audit_sourced_artifacts(project)
        assert not report.passed
        assert {finding.code for finding in report.findings} == {"unregistered-source"}
