from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from pelicanbench.source_rights import RightsAuditPolicy, audit_sourced_artifacts

DECISIONS_EMPTY = '{"schema_version": "1.0.0", "decisions": []}\n'


def _write_ledger(project: Path, payload: str = DECISIONS_EMPTY) -> None:
    sources = project / "data/sources"
    sources.mkdir(parents=True, exist_ok=True)
    (sources / "rights-ledger.json").write_text(payload, encoding="utf-8")


def _candidate_bundle(project: Path) -> tuple[Path, dict[str, object]]:
    bundle = project / "data/candidates/fixture"
    bundle.mkdir(parents=True)
    payload = b'<svg xmlns="http://www.w3.org/2000/svg"><circle r="2"/></svg>'
    (bundle / "fixture.svg").write_bytes(payload)
    manifest: dict[str, object] = {
        "schema_version": "1.0.0",
        "source_id": "candidate-fixture",
        "release_eligible": False,
        "admission_status": "pending-independent-review",
        "files": [
            {
                "local_path": "fixture.svg",
                "byte_length": len(payload),
                "sha256": "sha256:" + hashlib.sha256(payload).hexdigest(),
            }
        ],
    }
    (bundle / "manifest.json").write_text(json.dumps(manifest))
    return bundle, manifest


def test_metadata_only_candidate_rejects_complete_svg_in_attribution(tmp_path: Path) -> None:
    _write_ledger(tmp_path)
    bundle, manifest = _candidate_bundle(tmp_path)
    # This disposable SVG is authored by the test; no restricted source is copied.
    manifest["model_attribution"] = (bundle / "fixture.svg").read_text()
    (bundle / "fixture.svg").unlink()
    manifest["files"] = [{"local_path": None}]
    manifest["retention_status"] = "metadata-only"
    manifest["raw_artifact_bytes_retained"] = False
    (bundle / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="candidate"):
        audit_sourced_artifacts(tmp_path)


def test_metadata_only_candidate_rejects_substantial_prose_in_attribution(tmp_path: Path) -> None:
    _write_ledger(tmp_path)
    bundle, manifest = _candidate_bundle(tmp_path)
    (bundle / "fixture.svg").unlink()
    # Generated prose exercises the content boundary without retaining an article.
    manifest["model_attribution"] = "This is source content rather than model attribution. " * 100
    manifest["files"] = [{"local_path": None}]
    manifest["retention_status"] = "metadata-only"
    manifest["raw_artifact_bytes_retained"] = False
    (bundle / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="candidate"):
        audit_sourced_artifacts(tmp_path)


def test_candidate_label_does_not_authorize_unregistered_raw_svg(tmp_path: Path) -> None:
    _write_ledger(tmp_path)
    _candidate_bundle(tmp_path)
    report = audit_sourced_artifacts(tmp_path)
    assert not report.passed
    assert {item.code for item in report.findings} == {"candidate-rights-unrecorded"}


@pytest.mark.parametrize("decision", ["link-only-until-review", "derived-analysis-permitted"])
def test_candidate_bytes_need_redistribution_not_an_unrelated_use_decision(tmp_path, decision):
    _write_ledger(
        tmp_path,
        json.dumps(
            {
                "schema_version": "1.0.0",
                "decisions": [{"source_id": "candidate-fixture", "decision": decision}],
            }
        ),
    )
    _candidate_bundle(tmp_path)
    assert not audit_sourced_artifacts(tmp_path).passed


def test_candidate_permission_still_requires_exact_declared_bytes(tmp_path: Path) -> None:
    _write_ledger(
        tmp_path,
        json.dumps(
            {
                "schema_version": "1.0.0",
                "decisions": [{"source_id": "candidate-fixture", "decision": "redistributable"}],
            }
        ),
    )
    bundle, _manifest = _candidate_bundle(tmp_path)
    assert audit_sourced_artifacts(tmp_path).passed
    (bundle / "fixture.svg").write_text("changed bytes")
    report = audit_sourced_artifacts(tmp_path)
    assert not report.passed
    assert {item.code for item in report.findings} == {"candidate-fixity-mismatch"}


def test_metadata_only_candidate_cannot_retain_raw_bytes_even_for_known_source(tmp_path):
    _write_ledger(
        tmp_path,
        json.dumps(
            {
                "schema_version": "1.0.0",
                "decisions": [{"source_id": "candidate-fixture", "decision": "redistributable"}],
            }
        ),
    )
    bundle, manifest = _candidate_bundle(tmp_path)
    manifest["retention_status"] = "metadata-only"
    (bundle / "manifest.json").write_text(json.dumps(manifest))
    report = audit_sourced_artifacts(tmp_path)
    assert not report.passed
    assert {item.code for item in report.findings} == {"candidate-inventory-mismatch"}


def test_unmanifested_candidate_file_is_not_hidden_from_the_audit(tmp_path: Path) -> None:
    _write_ledger(tmp_path)
    bundle, _manifest = _candidate_bundle(tmp_path)
    (bundle / "manifest.json").unlink()
    assert not audit_sourced_artifacts(tmp_path).passed


def test_candidate_manifest_cannot_smuggle_raw_content_as_an_unknown_field(tmp_path):
    _write_ledger(tmp_path)
    bundle, manifest = _candidate_bundle(tmp_path)
    (bundle / "fixture.svg").unlink()
    manifest["raw_svg"] = "copied source content"
    (bundle / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="metadata inventory"):
        audit_sourced_artifacts(tmp_path)


@pytest.mark.parametrize(
    ("scope", "field", "value"),
    [
        ("file", "sha256", {"raw_svg": '<svg xmlns="http://www.w3.org/2000/svg"/>'}),
        ("file", "sha256", "sha256:not-a-digest"),
        ("file", "upstream_git_blob", "main"),
        ("file", "upstream_revision", ["1" * 40]),
        ("file", "byte_length", True),
        ("file", "byte_length", "42"),
        ("file", "byte_length", 42.0),
        ("file", "publication_commit_time", {"raw_svg": "copied payload"}),
        ("file", "previous_local_path", ["source.svg"]),
        ("file", "url", {"raw_svg": "copied payload"}),
        ("file", "url", "data:image/svg+xml,<svg/>"),
        ("file", "url", "https://user@example.invalid/source"),
        ("manifest", "release_eligible", "false"),
        ("manifest", "empirical_release_claim_permitted", 0),
        ("manifest", "raw_artifact_bytes_retained", []),
        ("manifest", "current_source_ledger_decision", {"approval": "invented"}),
        ("manifest", "original_acquisition_revision", "main"),
        ("manifest", "original_inventory_sha256", {"raw_svg": "copied payload"}),
        ("manifest", "license_scope_url", 42),
        ("manifest", "model_attribution", {"raw_svg": "copied payload"}),
        ("manifest", "model_attribution", "data:image/svg+xml;base64,PHN2Zy8+"),
        ("manifest", "date_basis", "x" * 257),
        ("manifest", "source_id", "x" * 129),
        ("manifest", "license", "MIT plus copied source prose"),
        ("manifest", "retrieved_on", "2026-12-15T01:02:03Z"),
        ("manifest", "retrieved_on", "2026-02-30"),
        ("file", "publication_commit_time", "2026-12-15T01:02:03"),
        ("file", "publication_commit_time", "2026-12-15T25:02:03Z"),
        ("file", "publication_commit_time", "2026-12-15T01:02:03+02:99"),
        ("file", "upstream_path", "../source.svg"),
        ("file", "previous_local_path", "folder/source.svg"),
        ("file", "previous_local_path", "x" * 256),
        ("file", "url", "https://example.invalid/" + "x" * 2048),
    ],
)
def test_known_candidate_fields_cannot_retain_nested_or_wrongly_typed_payloads(
    tmp_path, scope, field, value
):
    _write_ledger(tmp_path)
    bundle, manifest = _candidate_bundle(tmp_path)
    (bundle / "fixture.svg").unlink()
    manifest["retention_status"] = "metadata-only"
    manifest["files"] = [{"local_path": None}]
    if scope == "manifest":
        manifest[field] = value
    else:
        manifest["files"][0][field] = value
    (bundle / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="candidate"):
        audit_sourced_artifacts(tmp_path)


def test_candidate_entry_limit_applies_across_manifests(tmp_path):
    _write_ledger(tmp_path)
    for name, count in (("first", 3), ("second", 2)):
        bundle = tmp_path / "data/candidates" / name
        bundle.mkdir(parents=True)
        (bundle / "manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": "1.0.0",
                    "source_id": name,
                    "retention_status": "metadata-only",
                    "files": [
                        {"local_path": None, "upstream_path": f"artifact-{i}.svg"}
                        for i in range(count)
                    ],
                }
            )
        )
    policy = RightsAuditPolicy(max_records=5)
    assert audit_sourced_artifacts(tmp_path, policy=policy).passed
    path = tmp_path / "data/candidates/second/manifest.json"
    manifest = json.loads(path.read_text())
    manifest["files"].append({"local_path": None, "upstream_path": "artifact-extra.svg"})
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match=r"candidate.*record count limit"):
        audit_sourced_artifacts(tmp_path, policy=policy)


def test_candidate_symlink_cannot_read_outside_the_inventory(tmp_path):
    _write_ledger(tmp_path)
    bundle, _manifest = _candidate_bundle(tmp_path)
    (bundle / "fixture.svg").unlink()
    (bundle / "fixture.svg").symlink_to(tmp_path / "not-an-artifact")
    with pytest.raises(ValueError, match="symbolic"):
        audit_sourced_artifacts(tmp_path)


def test_metadata_queue_does_not_include_project_authored_documents(tmp_path):
    _write_ledger(tmp_path)
    bundle, manifest = _candidate_bundle(tmp_path)
    (bundle / "fixture.svg").unlink()
    manifest["files"] = []
    manifest["retention_status"] = "metadata-only"
    (bundle / "manifest.json").write_text(json.dumps(manifest))
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "source-guide.md").write_text("Project-authored candidate review instructions.\n")
    assert audit_sourced_artifacts(tmp_path).passed


@pytest.mark.parametrize("change", ["object", "source", "entries", "entry", "path", "duplicate"])
def test_malformed_candidate_inventory_fails_closed(tmp_path, change):
    _write_ledger(tmp_path)
    bundle, manifest = _candidate_bundle(tmp_path)
    if change == "object":
        payload = []
    elif change == "source":
        payload = manifest | {"source_id": False}
    elif change == "entries":
        payload = manifest | {"files": {}}
    elif change == "entry":
        payload = manifest | {"files": [[]]}
    elif change == "path":
        payload = manifest | {"files": [{"local_path": "../outside.svg"}]}
    else:
        payload = manifest | {"files": [{"local_path": "a.svg"}, {"local_path": "a.svg"}]}
    (bundle / "manifest.json").write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="candidate"):
        audit_sourced_artifacts(tmp_path)


def test_candidate_inventory_and_authorized_bytes_remain_bounded(tmp_path):
    _write_ledger(
        tmp_path,
        json.dumps(
            {
                "schema_version": "1.0.0",
                "decisions": [{"source_id": "candidate-fixture", "decision": "redistributable"}],
            }
        ),
    )
    _candidate_bundle(tmp_path)
    with pytest.raises(ValueError, match="record count limit"):
        audit_sourced_artifacts(tmp_path, policy=RightsAuditPolicy(max_records=1))
    with pytest.raises(ValueError, match="byte limit"):
        audit_sourced_artifacts(tmp_path, policy=RightsAuditPolicy(max_artifact_bytes=1))


def test_committed_sourced_artifacts_are_rights_covered(root: Path) -> None:
    report = audit_sourced_artifacts(root)
    assert report.passed
    assert report.artifact_count > 0
    # The derived empirical panel and historical fixtures are covered by ledger
    # decisions or project-original declarations.
    assert report.findings == ()


def test_unregistered_source_is_rejected(tmp_path: Path) -> None:
    project = tmp_path / "project"
    fixtures = project / "data/fixtures"
    fixtures.mkdir(parents=True)
    _write_ledger(project)
    (fixtures / "corpus.jsonl").write_text(
        json.dumps({"source_id": "mystery-blog", "title": "A foreign post"}) + "\n",
        encoding="utf-8",
    )
    report = audit_sourced_artifacts(project)
    assert not report.passed
    assert any(
        item.code == "unregistered-source" and "mystery-blog" in item.message
        for item in report.findings
    )


def test_project_original_declaration_is_sufficient(tmp_path: Path) -> None:
    project = tmp_path / "project"
    fixtures = project / "data/fixtures"
    fixtures.mkdir(parents=True)
    _write_ledger(project)
    (fixtures / "original.jsonl").write_text(
        json.dumps({"source_id": "fixture-007", "rights_status": "project-original-fixture"})
        + "\n",
        encoding="utf-8",
    )
    report = audit_sourced_artifacts(project)
    assert report.passed
    assert report.artifact_count == 1


def test_ledger_decision_covers_source(tmp_path: Path) -> None:
    project = tmp_path / "project"
    fixtures = project / "data/fixtures"
    fixtures.mkdir(parents=True)
    _write_ledger(
        project,
        json.dumps(
            {
                "schema_version": "1.0.0",
                "decisions": [
                    {
                        "source_id": "granted-source",
                        "decision": "redistributable",
                        "rationale": "Permission granted.",
                        "artifact_class": "text",
                    }
                ],
            }
        )
        + "\n",
    )
    (fixtures / "x.jsonl").write_text(
        json.dumps({"source_id": "granted-source", "title": "Permitted"}) + "\n",
        encoding="utf-8",
    )
    assert audit_sourced_artifacts(project).passed


def test_missing_source_id_is_an_error(tmp_path: Path) -> None:
    project = tmp_path / "project"
    fixtures = project / "data/fixtures"
    fixtures.mkdir(parents=True)
    _write_ledger(project)
    (fixtures / "broken.jsonl").write_text('{"title": "no source"}\n', encoding="utf-8")
    report = audit_sourced_artifacts(project)
    assert not report.passed
    assert any(item.code == "missing-source-id" for item in report.findings)


def test_malformed_ledger_and_records_fail_closed(tmp_path: Path) -> None:
    project = tmp_path / "project"
    (project / "data/fixtures").mkdir(parents=True)
    _write_ledger(project, '{"schema_version": "1.0.0"}\n')
    with pytest.raises(ValueError, match="decisions list"):
        audit_sourced_artifacts(project)

    _write_ledger(project)
    (project / "data/fixtures" / "bad.jsonl").write_text('["not", "an", "object"]\n')
    with pytest.raises(ValueError, match="JSON object"):
        audit_sourced_artifacts(project)


@pytest.mark.parametrize("schema_version", [None, "0.9.0", "2.0.0"])
def test_unsupported_ledger_schema_requires_explicit_migration(
    tmp_path: Path, schema_version: str | None
) -> None:
    project = tmp_path / "project"
    (project / "data/fixtures").mkdir(parents=True)
    ledger: dict[str, object] = {"decisions": []}
    if schema_version is not None:
        ledger["schema_version"] = schema_version
    _write_ledger(project, json.dumps(ledger) + "\n")

    with pytest.raises(ValueError, match="unsupported rights-ledger schema"):
        audit_sourced_artifacts(project)


def test_blank_lines_are_ignored(tmp_path: Path) -> None:
    project = tmp_path / "project"
    fixtures = project / "data/fixtures"
    fixtures.mkdir(parents=True)
    _write_ledger(project)
    (fixtures / "blank.jsonl").write_text(
        json.dumps({"source_id": "fixture-a", "rights_status": "project-original"})
        + "\n\n"
        + json.dumps({"source_id": "fixture-b", "rights_status": "project-original-fixture"})
        + "\n",
        encoding="utf-8",
    )
    report = audit_sourced_artifacts(project)
    assert report.passed
    assert report.artifact_count == 2


@pytest.mark.parametrize(
    "extra",
    [
        {"content_text": "Restricted source body"},
        {"commentary": "Restricted source commentary"},
        {"annotations": {"raw_svg": "<svg/>"}},
        {"rights_status": "project-original-fixture", "text": "A copied source body"},
    ],
)
def test_link_only_decision_does_not_authorize_content_or_self_declaration(tmp_path, extra):
    fixtures = tmp_path / "data/derived"
    fixtures.mkdir(parents=True)
    _write_ledger(
        tmp_path,
        json.dumps(
            {
                "schema_version": "1.0.0",
                "decisions": [
                    {
                        "source_id": "restricted",
                        "decision": "link-only-until-review",
                        "artifact_class": "post text and images",
                        "rationale": "Only bibliographic metadata is permitted.",
                    }
                ],
            }
        ),
    )
    record = {"source_id": "restricted", "url": "https://example.invalid/post", **extra}
    (fixtures / "case.jsonl").write_text(json.dumps(record) + "\n")
    report = audit_sourced_artifacts(tmp_path)
    assert not report.passed
    assert {finding.code for finding in report.findings} == {"rights-use-incompatible"}


def test_metadata_only_atom_export_remains_compatible_with_link_only_decision(tmp_path):
    from pelicanbench.simon_corpus import parse_simon_atom, write_simon_atom_corpus

    _write_ledger(
        tmp_path,
        json.dumps(
            {
                "schema_version": "1.0.0",
                "decisions": [
                    {
                        "source_id": "simon-tag-archive",
                        "decision": "link-only-until-review",
                        "artifact_class": "post text and images",
                        "rationale": "Only bibliographic metadata is permitted.",
                    }
                ],
            }
        ),
    )
    corpus = parse_simon_atom(
        '<feed xmlns="http://www.w3.org/2005/Atom"><title>Fixture</title>'
        "<entry><id>entry-1</id><title>Fixture title</title>"
        "<content>Restricted fixture source body</content></entry></feed>"
    )
    write_simon_atom_corpus(corpus, tmp_path / "data/derived/metadata.jsonl")
    report = audit_sourced_artifacts(tmp_path)
    assert report.passed and report.artifact_count == 1


@pytest.mark.parametrize("decision", ["", "unknown-policy", None])
def test_unknown_ledger_decision_cannot_authorize_content(tmp_path, decision):
    _write_ledger(
        tmp_path,
        json.dumps(
            {
                "schema_version": "1.0.0",
                "decisions": [{"source_id": "unknown", "decision": decision}],
            }
        ),
    )
    with pytest.raises(ValueError, match="rights decision"):
        audit_sourced_artifacts(tmp_path)
