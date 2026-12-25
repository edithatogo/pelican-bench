"""The provider handoff preserves the human gates and refuses ambiguous worktrees."""

from __future__ import annotations

import json
import runpy
import subprocess

import pytest


@pytest.fixture
def provider_handoff(root, tmp_path, monkeypatch):
    module = runpy.run_path(str(root / "scripts/prepare_publication_provider.py"))
    provider = tmp_path / "provider"
    paper = provider / "publishing/arxiv/paper"
    paper.mkdir(parents=True)
    (paper / "latexmkrc").write_text("reviewed compiler configuration")
    (paper / "readiness-manifest.json").write_text('{"human_gates":["authorship"]}')
    (paper / "example.tex").write_text("template example")
    bundle = tmp_path / "bundle"
    source = bundle / "arxiv/paper"
    source.mkdir(parents=True)
    (source / "main.tex").write_text("actual draft")
    (source / "references.bib").write_text("actual references")
    (source / "metadata.json").write_text(
        json.dumps(
            {
                "title": "Methods alpha",
                "abstract": "The actual authored abstract; scientific acceptance remains pending.",
                "authors": [{"name": "Author"}],
                "primary_category": "cs.CV",
                "secondary_categories": ["cs.AI"],
                "license_decision": "review-required-before-submission",
                "submission_status": "not-submitted",
            }
        )
    )
    (source / "figures").mkdir()
    (source / "figures/methods.tex").write_text("native methods figure")
    (bundle / ".sourceright").mkdir()
    (bundle / ".sourceright/references.verification.json").write_text("{}")
    monkeypatch.setattr(
        subprocess,
        "check_output",
        lambda command, **_kwargs: module["PROVIDER_COMMIT"] if "rev-parse" in command else "",
    )
    return module["prepare"], bundle, provider, paper


def test_provider_staging_preserves_build_and_human_gates(provider_handoff):
    prepare, bundle, provider, paper = provider_handoff
    prepare(bundle, provider)
    assert (paper / "main.tex").read_text() == "actual draft"
    assert (paper / "figures/methods.tex").read_text() == "native methods figure"
    assert json.loads((paper / "metadata.json").read_text())["abstract"] == (
        "The actual authored abstract; scientific acceptance remains pending."
    )
    assert (paper / "latexmkrc").read_text() == "reviewed compiler configuration"
    assert json.loads((paper / "readiness-manifest.json").read_text()) == {
        "human_gates": ["authorship"]
    }
    assert not (paper / "example.tex").exists()
    assert json.loads((paper / "metadata.json").read_text())["license"] == (
        "review-required-before-submission"
    )


@pytest.mark.parametrize("state", ["wrong-revision", "dirty-checkout"])
def test_provider_staging_refuses_before_mutation(provider_handoff, monkeypatch, state):
    prepare, bundle, provider, paper = provider_handoff
    monkeypatch.setattr(
        subprocess,
        "check_output",
        lambda command, **_kwargs: (
            "0" * 40
            if state == "wrong-revision"
            else "18cb345a12664b9564e7c86f9b6e08ab31f8c234"
            if "rev-parse" in command
            else "?? paper/untracked-author-notes.txt"
        ),
    )
    with pytest.raises(ValueError):
        prepare(bundle, provider)
    assert (paper / "example.tex").read_text() == "template example"


def test_provider_staging_refuses_submitted_metadata(provider_handoff):
    prepare, bundle, provider, paper = provider_handoff
    path = bundle / "arxiv/paper/metadata.json"
    metadata = json.loads(path.read_text())
    metadata["submission_status"] = "submitted"
    path.write_text(json.dumps(metadata))
    with pytest.raises(ValueError, match="non-submitted"):
        prepare(bundle, provider)
    assert (paper / "example.tex").exists()


def test_provider_staging_refuses_missing_abstract_before_mutation(provider_handoff):
    prepare, bundle, provider, paper = provider_handoff
    path = bundle / "arxiv/paper/metadata.json"
    metadata = json.loads(path.read_text())
    metadata.pop("abstract")
    path.write_text(json.dumps(metadata))
    with pytest.raises(ValueError, match="authored manuscript abstract"):
        prepare(bundle, provider)
    assert (paper / "example.tex").exists()
