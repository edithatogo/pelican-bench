from __future__ import annotations

import hashlib
import os
import runpy
import shutil
import subprocess
from pathlib import Path

import pytest


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=SBOM fixture",
            "-c",
            "user.email=fixture@example.invalid",
            *args,
        ],
        cwd=root,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def sbom_repo(root: Path, tmp_path: Path, monkeypatch):
    project = tmp_path / "repo"
    project.mkdir()
    _git(project, "init", "--quiet")
    (project / "pyproject.toml").write_text(
        '[project]\nname="pelicanbench"\nversion="1.0"\ndependencies=["dep>=2"]\n'
        '[project.optional-dependencies]\noptional=["choice>=1"]\n'
    )
    (project / "uv.lock").write_text(
        'version=1\n[[package]]\nname="pelicanbench"\nversion="1.0"\n'
        'source={editable="."}\n'
        '[[package]]\nname="dep"\nversion="2.0"\n'
        'source={registry="https://pypi.org/simple"}\n'
        '[[package]]\nname="choice"\nversion="1.0"\n'
        'source={registry="https://pypi.org/simple"}\n'
        """resolution-markers=["python_version < '3.15'"]\n"""
        '[[package]]\nname="choice"\nversion="2.0"\n'
        'source={registry="https://pypi.org/simple"}\n'
        """resolution-markers=["python_version >= '3.15'"]\n"""
        '[[package]]\nname="choice"\nversion="2.0"\n'
        'source={url="https://example.invalid/choice-2.0.tar.gz"}\n'
    )
    (project / "constraints").mkdir()
    (project / "constraints/reference-environment.txt").write_text("dep==0.1\nold-only==9.0\n")
    (project / "viewer.js").write_text("const answer = 42;\n")
    _git(project, "add", ".")
    namespace = runpy.run_path(str(root / "scripts/generate_sbom.py"))
    build = namespace["build_sbom"]
    monkeypatch.setitem(build.__globals__, "ROOT", project)
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1800000000")
    return project, build


def test_sbom_uses_current_universal_lock_instead_of_historical_constraints(sbom_repo):
    project, build = sbom_repo
    document = build()
    dependency = next(item for item in document["packages"] if item["name"] == "dep")
    assert dependency["versionInfo"] == "2.0"
    assert dependency["SPDXID"] == "SPDXRef-Package-dep"
    assert not any(item["name"] == "old-only" for item in document["packages"])
    assert sum(item["name"] == "pelicanbench" for item in document["packages"]) == 1
    scope = document["creationInfo"]["comment"]
    assert "universal uv.lock" in scope and "not an installed-runtime attestation" in scope
    assert hashlib.sha256((project / "uv.lock").read_bytes()).hexdigest() in scope
    assert {item["fileName"] for item in document["files"]} == {
        "constraints/reference-environment.txt",
        "pyproject.toml",
        "uv.lock",
        "viewer.js",
    }


def test_sbom_keeps_distinct_universal_versions_and_sources(sbom_repo):
    _, build = sbom_repo
    document = build()
    candidates = [item for item in document["packages"] if item["name"] == "choice"]
    assert sorted(item["versionInfo"] for item in candidates) == ["1.0", "2.0", "2.0"]
    ids = {item["SPDXID"] for item in candidates}
    assert len(ids) == 3
    assert all("resolution-markers" in item["comment"] for item in candidates)
    edges = {
        item["relatedSpdxElement"]
        for item in document["relationships"]
        if item["relationshipType"] == "DEPENDS_ON"
    }
    assert ids <= edges
    all_ids = [item["SPDXID"] for item in document["packages"]]
    assert len(all_ids) == len(set(all_ids))


def test_sbom_rejects_duplicate_locked_identity(sbom_repo):
    project, build = sbom_repo
    with (project / "uv.lock").open("a") as stream:
        stream.write(
            '[[package]]\nname="dep"\nversion="2.0"\nsource={registry="https://pypi.org/simple"}\n'
        )
    with pytest.raises(ValueError, match="duplicate locked package identity"):
        build()


def test_untracked_environments_and_generated_files_cannot_pollute_sbom(sbom_repo):
    project, build = sbom_repo
    before = build()
    for relative in (
        "node_modules/example/index.js",
        ".venv/lib/example.py",
        "venv/lib/example.py",
        "artifacts/generated.json",
        "untracked.md",
    ):
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("not part of the reviewed source\n")
    assert build() == before
    (project / "viewer.js").write_text("const answer = 43;\n")
    changed = next(item for item in build()["files"] if item["fileName"] == "viewer.js")
    original = next(item for item in before["files"] if item["fileName"] == "viewer.js")
    assert changed["checksums"] != original["checksums"]


def test_symlinks_hash_link_text_without_reading_targets_and_file_ids_are_unique(
    sbom_repo, tmp_path: Path
):
    project, build = sbom_repo
    target = tmp_path / "external.txt"
    target.write_text("outside the source checkout\n")
    (project / "link").symlink_to(target)
    (project / "dangling").symlink_to("missing-target")
    (project / "same-name.py").write_text("pass\n")
    (project / "same").mkdir()
    (project / "same/name.py").write_text("pass\n")
    (project / "tab\tand\nnewline.py").write_text("pass\n")
    _git(project, "add", ".")
    before = build()
    link = next(item for item in before["files"] if item["fileName"] == "link")
    expected = hashlib.sha256(os.fsencode(str(target))).hexdigest()
    assert link["checksums"][0]["checksumValue"] == expected
    assert "target was not read" in link["comment"]
    ids = [item["SPDXID"] for item in before["files"]]
    assert len(ids) == len(set(ids))
    target.unlink()
    assert build() == before


def test_symlinked_parent_directory_is_rejected(sbom_repo, tmp_path: Path):
    project, build = sbom_repo
    (project / "tracked").mkdir()
    (project / "tracked/inside.py").write_text("pass\n")
    _git(project, "add", ".")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "inside.py").write_text("external bytes\n")
    shutil.rmtree(project / "tracked")
    (project / "tracked").symlink_to(outside, target_is_directory=True)
    with pytest.raises(OSError):
        build()


def test_initialized_submodule_includes_only_its_tracked_sources(sbom_repo, tmp_path: Path):
    project, build = sbom_repo
    upstream = tmp_path / "upstream"
    upstream.mkdir()
    _git(upstream, "init", "--quiet")
    (upstream / "nested.js").write_text("const source = true;\n")
    _git(upstream, "add", ".")
    _git(upstream, "commit", "--quiet", "-m", "fixture")
    _git(
        project,
        "-c",
        "protocol.file.allow=always",
        "submodule",
        "add",
        "--quiet",
        str(upstream),
        "third_party/tool",
    )
    (project / "third_party/tool/untracked.py").write_text("not tracked\n")
    files = {item["fileName"] for item in build()["files"]}
    assert "third_party/tool/nested.js" in files
    assert "third_party/tool/untracked.py" not in files


def test_missing_tracked_source_fails_instead_of_silently_shrinking_inventory(sbom_repo):
    project, build = sbom_repo
    (project / "viewer.js").unlink()
    with pytest.raises(FileNotFoundError):
        build()
