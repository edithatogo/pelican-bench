from __future__ import annotations

import importlib.metadata
import importlib.util
import json
import sys
from pathlib import Path

import pytest

import pelicanbench
from pelicanbench.versioning import canonical_release_version, project_version, release_metadata

pytestmark = pytest.mark.unit


def test_runtime_version_reads_distribution_metadata():
    assert pelicanbench.__version__ == importlib.metadata.version("pelicanbench")
    with pytest.raises(AttributeError, match="no attribute"):
        _ = pelicanbench.unknown_public_attribute


def test_source_import_needs_no_installed_version_but_version_access_does(monkeypatch):
    """Preserve the supported source-only statistical reference environment."""
    calls = []

    def absent(name):
        calls.append(name)
        raise importlib.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(importlib.metadata, "version", absent)
    name = "pelicanbench_source_version_fixture"
    source = Path(pelicanbench.__file__)
    spec = importlib.util.spec_from_file_location(
        name, source, submodule_search_locations=[str(source.parent)]
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.setitem(sys.modules, f"{name}.models", sys.modules["pelicanbench.models"])
    spec.loader.exec_module(module)
    assert module.BenchmarkTask is pelicanbench.BenchmarkTask
    assert not calls
    with pytest.raises(importlib.metadata.PackageNotFoundError):
        _ = module.__version__
    assert calls == ["pelicanbench"]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1.2.3", "1.2.3"),
        ("1.2.3-alpha.1", "1.2.3a1"),
        ("1.2.3a1", "1.2.3a1"),
        ("1.2.3-beta.2", "1.2.3b2"),
        ("1.2.3b2", "1.2.3b2"),
        ("1.2.3-rc.3", "1.2.3rc3"),
        ("1.2.3rc3", "1.2.3rc3"),
    ],
)
def test_supported_release_spellings(value, expected):
    assert canonical_release_version(value) == expected


@pytest.mark.parametrize(
    "value", ["1.2", "01.2.3", "1.2.3a01", "v1.2.3", "1.2.3.dev1", "1.2.3+local", "1.2.3-dirty"]
)
def test_non_release_versions_are_not_citable_as_releases(value):
    with pytest.raises(ValueError, match="release requires"):
        canonical_release_version(value)


def test_project_version_retains_static_fixture_support_and_dynamic_authority():
    assert project_version({"name": "fixture", "version": "1.0"}) == "1.0"
    assert (
        project_version({"name": "pelicanbench", "dynamic": ["version"]})
        == pelicanbench.__version__
    )
    with pytest.raises(ValueError, match="authority"):
        project_version({"name": "fixture"})


def test_release_metadata_adds_only_the_built_version(root):
    documents = release_metadata(root, "1.2.3a1")
    for name, document in documents.items():
        template = json.loads((root / name).read_text())
        assert "version" not in template
        assert document == template | {"version": "1.2.3a1"}
    with pytest.raises(ValueError, match="canonical"):
        release_metadata(root, "1.2.3-alpha.1")


def test_authored_citation_version_cannot_be_silently_overridden(tmp_path):
    (tmp_path / "CITATION.cff").write_text('{"version":"0.4.0a1"}')
    with pytest.raises(ValueError, match="version-free"):
        release_metadata(tmp_path, "1.2.3a1")
