from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

from pelicanbench.ontology import Ontology

pytestmark = pytest.mark.contract

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/prepare_ontology_registration.py"


def _module():
    spec = importlib.util.spec_from_file_location("ontology_registration_preparation", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_preparation_preserves_every_existing_export_and_keeps_registration_open(
    root: Path, tmp_path: Path
):
    module = _module()
    output = tmp_path / "proposal"
    result = module.prepare(root, output)
    exports = json.loads((output / "target/ontology.jsonld").read_text())
    reference = {
        row["path"]: row["jsonld_sha256_after"]
        for row in json.loads(
            (
                root
                / "benchmark/evidence/completion-2026-12-15/t03-ontology-hardening-compatibility.json"
            ).read_text()
        )["sources"]
    }
    assert len(exports) == len(result["source_records"]) == 7
    for document, record in zip(exports, result["source_records"], strict=True):
        path = root / record["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["source_sha256"]
        assert document == Ontology.load(path).to_jsonld()
        assert record["export_sha256"] == reference[record["path"]]
    assert result["namespace_status"] == "registration-planned"
    assert result["registered"] is False
    assert result["expert_review_complete"] is False
    assert result["apache_executed"] is False
    assert result["target_availability_verified"] is False
    assert result["target_media_type_verified"] is False
    assert result["upstream_directory"] == "ids/pelicanbench"
    assert result["trace_cases"]
    assert {case["status"] for case in result["trace_cases"]} == {302, 303}
    assert not list((output / "registration").rglob("*.jsonld"))
    assert (
        "@REVIEWED_ONTOLOGY_DOCUMENT_URL@"
        in (output / "registration/ids/pelicanbench/.htaccess.template").read_text()
    )


@pytest.mark.parametrize(
    "url",
    [
        "https://w3id.org/pelicanbench/ontology",
        "https://w3id.org/pelicanbench/ontology#Concept",
        "https://w3id.org/pelicanbench/ontology/pb:pelican/pelican",
    ],
)
def test_fragment_and_exported_identifier_paths_reach_the_document(root: Path, url: str):
    template = (root / "docs/namespace-registration/identifier.htaccess.template").read_text()
    assert _module().trace_redirect(template, url) == (
        303,
        "@REVIEWED_ONTOLOGY_DOCUMENT_URL@",
    )


@pytest.mark.parametrize(
    "url",
    [
        "https://w3id.org/pelicanbench/ontology-other",
        "https://w3id.org/pelicanbench-extra/ontology",
        "https://example.invalid/pelicanbench/ontology",
        "http://w3id.org/pelicanbench/ontology",
    ],
)
def test_unrelated_paths_are_not_routed_to_the_ontology(root: Path, url: str):
    template = (root / "docs/namespace-registration/identifier.htaccess.template").read_text()
    assert _module().trace_redirect(template, url) is None


def test_malformed_flags_or_wrong_directory_prefix_fail_validation(root: Path):
    module = _module()
    template = (root / "docs/namespace-registration/identifier.htaccess.template").read_text()
    with pytest.raises(ValueError, match="flags"):
        module.trace_redirect(
            template.replace("[R=303,L]", "[R=303, L]"), "https://w3id.org/pelicanbench/ontology"
        )
    assert (
        module.trace_redirect(
            template.replace("^ontology", "^/pelicanbench/ontology"),
            "https://w3id.org/pelicanbench/ontology",
        )
        is None
    )


def test_preparation_is_deterministic_and_does_not_overwrite_prior_evidence(
    root: Path, tmp_path: Path
):
    module = _module()
    first, second = tmp_path / "one", tmp_path / "two"
    assert module.prepare(root, first) == module.prepare(root, second)
    for path in first.rglob("*"):
        if path.is_file():
            assert path.read_bytes() == (second / path.relative_to(first)).read_bytes()
    with pytest.raises(FileExistsError, match="new directory"):
        module.prepare(root, first)
