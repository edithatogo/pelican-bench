from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.contract


def _module(name, relative):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).resolve().parents[2] / relative
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


publication = _module("immutable_release", "scripts/publish_github_release.py")
packaging = _module("complete_release", "scripts/package_release.py")


class FakeReleaseClient:
    def __init__(self, *, exists=True, assets=None):
        self.exists = exists
        self.assets = dict(assets or {})
        self.writes = []
        self.reads = 0
        self.mutate_after_upload = False

    def get_release(self, tag):
        self.reads += 1
        return {"id": 17, "tag_name": tag} if self.exists else None

    def list_assets(self, _release_id):
        return [
            {
                "id": index + 1,
                "name": name,
                "state": "uploaded",
                "size": len(payload),
                "digest": "sha256:" + hashlib.sha256(payload).hexdigest(),
            }
            for index, (name, payload) in enumerate(self.assets.items())
        ]

    def asset_digest(self, asset, expected_size):
        assert asset["size"] == expected_size
        return asset["digest"]

    def create_release(self, tag, files):
        self.writes.append(("create", tag))
        self.exists = True
        self._store(files)

    def upload_assets(self, tag, files):
        self.writes.append(("upload", tag))
        assert not {path.name for path in files} & self.assets.keys()
        self._store(files)

    def _store(self, files):
        for path in files:
            self.assets[path.name] = path.read_bytes()
        if self.mutate_after_upload:
            self.assets[files[0].name] = b"changed after upload"


def _files(tmp_path):
    files = [tmp_path / "package.whl", tmp_path / "release-manifest.json"]
    for index, path in enumerate(files):
        path.write_bytes(f"artifact {index}".encode())
    return files


def test_dry_run_reads_existing_identity_without_mutating(tmp_path: Path):
    client = FakeReleaseClient(exists=False)
    result = publication.publish_release("v1.0.0", _files(tmp_path), client)
    assert result["status"] == "dry-run"
    assert result["external_writes_executed"] is False
    assert len(result["missing_assets"]) == 2
    assert client.writes == []


def test_create_then_idempotent_replay_never_reuploads_existing_bytes(tmp_path: Path):
    files = _files(tmp_path)
    client = FakeReleaseClient(exists=False)
    created = publication.publish_release("v1.0.0", files, client, execute=True)
    assert created["status"] == "verified"
    assert client.writes == [("create", "v1.0.0")]
    repeated = publication.publish_release("v1.0.0", files, client, execute=True)
    assert repeated["status"] == "verified"
    assert repeated["external_writes_executed"] is False
    assert len(repeated["reused_assets"]) == 2
    assert client.writes == [("create", "v1.0.0")]


def test_existing_equal_asset_is_preserved_while_only_missing_asset_uploads(tmp_path: Path):
    files = _files(tmp_path)
    client = FakeReleaseClient(assets={files[0].name: files[0].read_bytes()})
    result = publication.publish_release("v1.0.0", files, client, execute=True)
    assert result["reused_assets"] == ["package.whl"]
    assert result["uploaded_assets"] == ["release-manifest.json"]
    assert client.writes == [("upload", "v1.0.0")]


@pytest.mark.parametrize("conflicting", [b"different size", b"tampered 0"])
def test_any_existing_mismatch_blocks_all_remote_writes(tmp_path: Path, conflicting):
    files = _files(tmp_path)
    client = FakeReleaseClient(assets={files[1].name: conflicting})
    with pytest.raises(ValueError, match="differs"):
        publication.publish_release("v1.0.0", files, client, execute=True)
    assert client.writes == []
    assert client.assets == {files[1].name: conflicting}


def test_local_basename_collisions_fail_before_remote_reads(tmp_path: Path):
    first = tmp_path / "a" / "receipt.json"
    second = tmp_path / "b" / "receipt.json"
    for path in (first, second):
        path.parent.mkdir()
        path.write_text("same bytes still have ambiguous identity")
    client = FakeReleaseClient()
    with pytest.raises(ValueError, match="basename collision"):
        publication.publish_release("v1.0.0", [first, second], client, execute=True)
    assert client.reads == 0
    assert client.writes == []


def test_case_only_collision_and_cli_label_syntax_are_rejected(tmp_path: Path):
    a, b = tmp_path / "Asset.zip", tmp_path / "asset.zip"
    a.write_bytes(b"a")
    b.write_bytes(b"b")
    with pytest.raises(ValueError, match="collision"):
        publication.local_assets([a, b])
    label = tmp_path / "file.zip#label"
    label.write_bytes(b"x")
    with pytest.raises(ValueError, match="safe"):
        publication.local_assets([label])


def test_local_links_oversize_and_empty_asset_sets_are_rejected(tmp_path: Path, monkeypatch):
    target = tmp_path / "original"
    target.write_bytes(b"123")
    link = tmp_path / "link"
    link.symlink_to(target)
    with pytest.raises(ValueError, match="ordinary"):
        publication.local_assets([link])
    with pytest.raises(ValueError, match="nonempty"):
        publication.local_assets([])
    monkeypatch.setattr(publication, "MAX_ASSET_BYTES", 2)
    with pytest.raises(ValueError, match="byte limit"):
        publication.local_assets([target])


def test_readback_difference_never_produces_success(tmp_path: Path):
    client = FakeReleaseClient(exists=False)
    client.mutate_after_upload = True
    with pytest.raises(ValueError, match="differs"):
        publication.publish_release("v1.0.0", _files(tmp_path), client, execute=True)


def test_duplicate_remote_names_and_incomplete_uploads_are_rejected(tmp_path: Path):
    files = _files(tmp_path)
    prepared = publication.local_assets(files)
    client = FakeReleaseClient(assets={files[0].name: files[0].read_bytes()})
    assets = client.list_assets(17)
    with pytest.raises(ValueError, match="duplicate"):
        publication.compare_assets(prepared, assets * 2, client)
    assets[0]["state"] = "starter"
    with pytest.raises(ValueError, match="differs"):
        publication.compare_assets(prepared, assets, client)


def test_github_upload_never_uses_clobber_and_creation_verifies_the_tag(monkeypatch):
    commands = []
    monkeypatch.setattr(
        publication.GitHubReleaseClient, "_mutation", lambda self, command: commands.append(command)
    )
    client = publication.GitHubReleaseClient("edithatogo/pelican-bench")
    client.create_release("v1.0.0", [Path("/tmp/asset.zip")])
    client.upload_assets("v1.0.0", [Path("/tmp/missing.zip")])
    assert "--verify-tag" in commands[0]
    assert "--generate-notes" in commands[0]
    assert all("--clobber" not in command for command in commands)


def test_authentication_failures_are_not_treated_as_missing_releases(monkeypatch):
    client = publication.GitHubReleaseClient("edithatogo/pelican-bench")
    monkeypatch.setattr(
        publication.subprocess,
        "run",
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=1, stdout="", stderr="gh: forbidden (HTTP 403)"
        ),
    )
    with pytest.raises(RuntimeError):
        client.get_release("v1.0.0")
    monkeypatch.setattr(
        publication.subprocess,
        "run",
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=1, stdout="", stderr="gh: not found (HTTP 404)"
        ),
    )
    assert client.get_release("v1.0.0") is None


@pytest.mark.parametrize("path_kind", ["missing", "ordinary-file"])
def test_asset_inventory_failure_replaces_stale_success_receipt(
    tmp_path: Path, monkeypatch, path_kind
):
    assets = tmp_path / "assets"
    if path_kind == "ordinary-file":
        assets.write_bytes(b"not a directory")
    output = tmp_path / "receipt.json"
    output.write_text(json.dumps({"status": "verified"}))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "publish",
            "--repository",
            "edithatogo/pelican-bench",
            "--tag",
            "v1.0.0",
            "--asset-directory",
            str(assets),
            "--output",
            str(output),
        ],
    )
    with pytest.raises(OSError):
        publication.main()
    result = json.loads(output.read_text())
    assert result["status"] == "failed"
    assert result["publication_verified"] is False


def test_complete_archive_preserves_nested_checksum_paths(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    package = Path("dist/complete-release")
    evidence = package / "evidence/receipt.json"
    evidence.parent.mkdir(parents=True)
    evidence.write_text(json.dumps({"fixture": True}) + "\n")
    expected = hashlib.sha256(evidence.read_bytes()).hexdigest()
    (package / "SHA256SUMS").write_text(f"{expected}  evidence/receipt.json\n")
    destination = packaging.build_complete_archive(package, Path("dist/complete.zip"), "1.0.0")
    with zipfile.ZipFile(destination) as archive:
        prefix = "pelican-bench-1.0.0-complete-release/"
        manifest = archive.read(prefix + "SHA256SUMS").decode()
        digest, relative = manifest.strip().split("  ", 1)
        assert digest == hashlib.sha256(archive.read(prefix + relative)).hexdigest()
    with pytest.raises(ValueError, match="outside"):
        packaging.build_complete_archive(package, package / "recursive.zip", "1.0.0")


@pytest.mark.parametrize("version", ["../../../../escape", "x/y", "x\\y", ".", "", "x\ny"])
def test_complete_archive_rejects_unsafe_version_before_writing(tmp_path: Path, version):
    destination = tmp_path / "result.zip"
    with pytest.raises(ValueError, match="single path component"):
        packaging.build_complete_archive(tmp_path, destination, version)
    assert not destination.exists()


@pytest.mark.parametrize(
    "mutation",
    [
        "missing",
        "mismatch",
        "extra",
        "duplicate",
        "escape",
        "absolute",
        "noncanonical",
        "self",
        "symlink",
        "directory-symlink",
        "empty",
        "malformed",
    ],
)
def test_complete_archive_rejects_invalid_checksum_inventory(tmp_path: Path, mutation):
    package = tmp_path / "package"
    package.mkdir()
    payload = package / "fixture.json"
    payload.write_bytes(b"fixture")
    digest = hashlib.sha256(payload.read_bytes()).hexdigest()
    row = f"{digest}  fixture.json\n"
    manifest_text = row
    if mutation == "missing":
        manifest_text += f"{digest}  missing.json\n"
    elif mutation == "mismatch":
        payload.write_bytes(b"changed")
    elif mutation == "extra":
        (package / "unlisted.json").write_bytes(b"unlisted")
    elif mutation == "duplicate":
        manifest_text += row
    elif mutation == "escape":
        manifest_text = f"{digest}  ../fixture.json\n"
    elif mutation == "absolute":
        manifest_text = f"{digest}  /fixture.json\n"
    elif mutation == "noncanonical":
        manifest_text = f"{digest}  ./fixture.json\n"
    elif mutation == "self":
        manifest_text += f"{digest}  SHA256SUMS\n"
    elif mutation == "symlink":
        payload.unlink()
        outside = tmp_path / "outside"
        outside.write_bytes(b"fixture")
        payload.symlink_to(outside)
    elif mutation == "directory-symlink":
        (package / "linked").symlink_to(tmp_path, target_is_directory=True)
    elif mutation == "empty":
        manifest_text = ""
    else:
        manifest_text = "no checksum here\n"
    (package / "SHA256SUMS").write_text(manifest_text)
    destination = tmp_path / "result.zip"
    with pytest.raises(ValueError):
        packaging.build_complete_archive(package, destination, "1.0.0")
    assert not destination.exists()


def test_complete_archive_requires_nested_checksum_manifests_in_root_inventory(tmp_path: Path):
    package = tmp_path / "package"
    nested = package / "publication-bundle" / "SHA256SUMS"
    nested.parent.mkdir(parents=True)
    nested.write_bytes(b"nested manifest bytes\n")
    digest = hashlib.sha256(nested.read_bytes()).hexdigest()
    (package / "SHA256SUMS").write_text(f"{digest}  publication-bundle/SHA256SUMS\n")
    output = packaging.build_complete_archive(package, tmp_path / "release.zip", "1.0.0")
    with zipfile.ZipFile(output) as archive:
        assert (
            archive.read("pelican-bench-1.0.0-complete-release/publication-bundle/SHA256SUMS")
            == nested.read_bytes()
        )
