from __future__ import annotations

import os
import subprocess
import sys

import pytest

from pelicanbench.corpus_cli import main
from pelicanbench.io import read_json, read_jsonl, write_jsonl

pytestmark = pytest.mark.integration


def test_corpus_cli_defaults_to_document_identity_and_exposes_legacy_replay(tmp_path):
    source = tmp_path / "source.jsonl"
    write_jsonl(
        source,
        [
            {
                "source_id": "project-original-shared-source",
                "record_id": name,
                "text": "The pelican bill is long.",
            }
            for name in ("document-a", "document-b")
        ],
    )
    current = tmp_path / "current.jsonl"
    legacy = tmp_path / "legacy.jsonl"
    assert main(["annotate-corpus", "--source", str(source), "--output", str(current)]) == 0
    replay = main(
        [
            "annotate-corpus",
            "--source",
            str(source),
            "--output",
            str(legacy),
            "--pipeline-version",
            "0.1.0",
        ],
    )
    assert replay == 0
    rows = read_jsonl(current)
    old_rows = read_jsonl(legacy)
    assert len({item["annotation_id"] for item in rows}) == 2
    assert len({item["idea_id"] for item in rows}) == 2
    assert {item["pipeline_version"] for item in rows} == {"0.2.0"}
    assert {item["annotation_id"] for item in old_rows} == {"ann:project-original-shared-source"}
    assert {item["pipeline_version"] for item in old_rows} == {"0.1.0"}
    assert read_json(current.with_suffix(".summary.json")) == read_json(
        legacy.with_suffix(".summary.json")
    )


@pytest.mark.parametrize("row_count", [0, 1])
def test_corpus_cli_rejects_an_unknown_version_without_writing_an_annotation(tmp_path, row_count):
    source = tmp_path / "source.jsonl"
    output = tmp_path / "output.jsonl"
    write_jsonl(
        source,
        [{"source_id": "fixture-original", "record_id": "doc", "text": "pelican"}] * row_count,
    )
    with pytest.raises(SystemExit) as error:
        main(
            [
                "annotate-corpus",
                "--source",
                str(source),
                "--output",
                str(output),
                "--pipeline-version",
                "0.3.0",
            ]
        )
    assert error.value.code == 2
    assert not output.exists()
    assert not output.with_suffix(".summary.json").exists()


def test_versioned_corpus_module_is_independently_executable(root, tmp_path):
    source = tmp_path / "source.jsonl"
    output = tmp_path / "output.jsonl"
    write_jsonl(source, [{"source_id": "fixture-original", "record_id": "doc", "text": "pelican"}])
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pelicanbench.corpus_cli",
            "annotate-corpus",
            "--source",
            str(source),
            "--output",
            str(output),
        ],
        cwd=root,
        env=os.environ | {"PYTHONPATH": str(root / "src")},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert read_jsonl(output)[0]["pipeline_version"] == "0.2.0"
