"""Release citation bytes must describe the distribution that produced the bundle."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pelicanbench.io import file_hash
from pelicanbench.publication import build_publication_bundle

pytestmark = pytest.mark.unit


def test_release_bundle_binds_canonical_version_without_editing_templates(
    root: Path, tmp_path: Path
) -> None:
    names = ("CITATION.cff", "codemeta.json")
    original = {name: (root / name).read_bytes() for name in names}
    output = tmp_path / "publication"
    manifest = build_publication_bundle(root, output, software_version="1.2.3rc2")
    records = {record.path: record for record in manifest.files}
    for name in names:
        source = json.loads(original[name])
        assert "version" not in source
        generated = output / "metadata" / name
        assert json.loads(generated.read_text()) == source | {"version": "1.2.3rc2"}
        record = records[f"metadata/{name}"]
        assert "sha256:" + record.sha256 == file_hash(generated)
        assert record.size_bytes == generated.stat().st_size
        assert (root / name).read_bytes() == original[name]
        assert f"metadata/{name}" in (output / "SHA256SUMS").read_text()


def test_draft_bundle_preserves_version_free_software_templates(root: Path, tmp_path: Path):
    output = tmp_path / "draft"
    build_publication_bundle(root, output)
    for name in ("CITATION.cff", "codemeta.json"):
        assert (output / "metadata" / name).read_bytes() == (root / name).read_bytes()


@pytest.mark.parametrize("version", ["1.2.3-alpha.1", "1.2.3.dev1", "1.2.3+modified"])
def test_invalid_release_identity_preserves_existing_bundle(
    root: Path, tmp_path: Path, version: str
):
    output = tmp_path / "publication"
    output.mkdir()
    retained = output / "retained.txt"
    retained.write_text("existing evidence\n")
    with pytest.raises(ValueError, match="release"):
        build_publication_bundle(root, output, software_version=version, overwrite=True)
    assert retained.read_text() == "existing evidence\n"
