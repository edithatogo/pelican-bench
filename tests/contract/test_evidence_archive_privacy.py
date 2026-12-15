"""Evidence archives must be completely scanned without weakening provider policy."""

from __future__ import annotations

import hashlib
import io
import json
import os
import runpy
import stat
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract


@pytest.fixture
def archive_scan(root: Path):
    return runpy.run_path(str(root / "scripts/scan_evidence_archives.py"))


def zipped(members: list[tuple[str | zipfile.ZipInfo, bytes]], **kwargs) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", **kwargs) as archive:
        for name, content in members:
            archive.writestr(name, content)
    return buffer.getvalue()


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        [
            "git",
            "-c",
            "user.name=Archive test",
            "-c",
            "user.email=archive@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "core.hooksPath=/dev/null",
            *args,
        ],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
    ).stdout.strip()


def commit(root: Path) -> str:
    git(root, "add", "--all")
    git(root, "commit", "-qm", "Fixture")
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def project(tmp_path: Path) -> tuple[Path, str, str]:
    root = tmp_path / "project"
    root.mkdir()
    git(root, "init", "-q")
    evidence = root / "benchmark/evidence"
    evidence.mkdir(parents=True)
    (evidence / "historical.zip").write_bytes(zipped([("image.bin", b"\xff\x00")]))
    base = commit(root)
    (evidence / "changed.zip").write_bytes(
        zipped(
            [
                ("data/example.json", b'{"synthetic":true}\n'),
                ("src/example.py", b"answer = 42\n"),
            ]
        )
    )
    return root, base, commit(root)


def provider(tmp_path: Path, *, privacy_changes=None, secrets_changes=None, malformed=False):
    root = tmp_path / "provider"
    (root / "scripts").mkdir(parents=True)
    (root / "privacy").mkdir()
    git(root, "init", "-q")
    privacy = {
        "engine": "presidio",
        "profile": "repository",
        "scope": "tracked",
        "status": "no_supported_identifiers_detected",
        "coverage_complete": True,
        "skipped_count": 0,
        "skipped": [],
        "skipped_omitted": 0,
        "blocking_findings": 0,
        "advisory_findings": 0,
        "reviewed_nonidentifier_count": 0,
    } | (privacy_changes or {})
    secrets = {
        "scanner": "gitleaks",
        "mode": "full_history",
        "status": "clean",
        "finding_count": 0,
        "detected_finding_count": 0,
        "reviewed_nonsecret_count": 0,
    } | (secrets_changes or {})
    common = (
        "import json, pathlib, subprocess, sys\n"
        "root = sys.argv[sys.argv.index('--root') + 1]\n"
        "files = subprocess.check_output(['git','-C',root,'ls-files','-z']).split(b'\\0')[:-1]\n"
    )
    privacy_code = (
        common
        + f"report = {privacy!r}\n"
        + (
            "report.setdefault('files_selected',len(files))\n"
            "report.setdefault('files_scanned',len(files))\n"
            "report['untrusted_extra'] = 'DO_NOT_RELAY_PROVIDER_VALUES'\n"
            "print(json.dumps(report))\n"
            "raise SystemExit(1 if report['blocking_findings'] else 0)\n"
        )
    )
    if malformed:
        privacy_code = "print('DO_NOT_RELAY_PROVIDER_VALUES')\n"
    (root / "scripts/privacy_scan.py").write_text(privacy_code)
    (root / "scripts/secrets_scan.py").write_text(
        common
        + f"report = {secrets!r}\nprint(json.dumps(report))\n"
        + "raise SystemExit(1 if report['finding_count'] else 0)\n"
    )
    for name in (
        "gitleaks.toml",
        "reviewed-findings.json",
        "reviewed-privacy-findings.json",
    ):
        (root / "privacy" / name).write_text("{}\n")
    return root, commit(root)


def test_changed_zip_selection_uses_immutable_git_blobs(archive_scan, project):
    root, base, head = project
    (root / "benchmark/evidence/changed.zip").write_bytes(b"dirty working file")
    selected = archive_scan["selected_archives"](root, base, head)
    assert [item["path"] for item in selected] == ["benchmark/evidence/changed.zip"]
    raw = archive_scan["git"](root, "cat-file", "blob", selected[0]["blob"])
    assert dict(archive_scan["zip_members"](raw)) == {
        "data/example.json": b'{"synthetic":true}\n',
        "src/example.py": b"answer = 42\n",
    }
    assert len(archive_scan["selected_archives"](root, None, head)) == 2


@pytest.mark.parametrize(
    "name",
    [
        "../escape.txt",
        "/absolute.txt",
        "C:/drive.txt",
        "a\\b.txt",
        ".git/config",
        "./a.txt",
        "a//b.txt",
        ".",
    ],
)
def test_unsafe_names_are_rejected_without_extraction(archive_scan, name):
    with pytest.raises(archive_scan["ArchiveError"]):
        list(archive_scan["zip_members"](zipped([(name, b"text")])))


@pytest.mark.parametrize(
    "problem",
    [
        "duplicate",
        "casefold",
        "symlink",
        "fifo",
        "directory",
        "binary",
        "utf8",
        "nested",
        "lfs",
        "archive-comment",
        "member-comment",
        "extra",
        "compression",
        "nul-name",
        "encrypted",
    ],
)
def test_unsupported_zip_members_fail_closed(archive_scan, problem):
    name = zipfile.ZipInfo("safe.txt")
    content, options = b"safe text", {}
    extra = []
    if problem == "duplicate":
        extra = [("safe.txt", b"other")]
    elif problem == "casefold":
        extra = [("SAFE.txt", b"other")]
    elif problem in {"symlink", "fifo"}:
        name.external_attr = (
            (stat.S_IFLNK if problem == "symlink" else stat.S_IFIFO) | 0o600
        ) << 16
    elif problem == "directory":
        name = zipfile.ZipInfo("directory/")
        content = b""
    elif problem == "binary":
        content = b"prefix\x00suffix"
    elif problem == "utf8":
        content = b"prefix\xffsuffix"
    elif problem == "nested":
        name = zipfile.ZipInfo("nested.zip")
    elif problem == "lfs":
        content = b"version https://git-lfs.github.com/spec/v1\n"
    elif problem == "member-comment":
        name.comment = b"unscanned metadata"
    elif problem == "extra":
        name.extra = struct.pack("<HH", 0xCAFE, 4) + b"data"
    elif problem == "compression":
        name.compress_type = zipfile.ZIP_BZIP2
    with (
        pytest.warns(UserWarning)
        if problem == "duplicate"
        else __import__("contextlib").nullcontext()
    ):
        raw = zipped([(name, content), *extra], **options)
    if problem == "archive-comment":
        buffer = io.BytesIO(raw)
        with zipfile.ZipFile(buffer, "a") as archive:
            archive.comment = b"unscanned metadata"
        raw = buffer.getvalue()
    elif problem == "nul-name":
        raw = raw.replace(b"safe.txt", b"safe\x00txt")
    elif problem == "encrypted":
        raw = bytearray(raw)
        struct.pack_into("<H", raw, 6, 1)
        struct.pack_into("<H", raw, raw.index(b"PK\x01\x02") + 8, 1)
        raw = bytes(raw)
    with pytest.raises((archive_scan["ArchiveError"], zipfile.BadZipFile)):
        list(archive_scan["zip_members"](raw))


@pytest.mark.parametrize(
    "problem",
    [
        "crc",
        "false-size",
        "trailing-data",
        "padding",
        "ratio",
        "count",
        "member-size",
        "archive-size",
    ],
)
def test_zip_bounds_check_actual_streams_and_metadata(archive_scan, monkeypatch, problem):
    raw = bytearray(zipped([("data.txt", b"a" * 1024)], compression=zipfile.ZIP_DEFLATED))
    central = raw.index(b"PK\x01\x02")
    footer = raw.index(b"PK\x05\x06")
    globals_ = archive_scan["zip_members"].__globals__
    if problem == "crc":
        struct.pack_into("<L", raw, 14, 0)
        struct.pack_into("<L", raw, central + 16, 0)
    elif problem == "false-size":
        struct.pack_into("<L", raw, 22, 1)
        struct.pack_into("<L", raw, central + 24, 1)
    elif problem == "trailing-data":
        raw.extend(b"hidden")
    elif problem == "padding":
        raw[central:central] = b"hidden"
        struct.pack_into("<L", raw, footer + 6 + 16, central + 6)
    elif problem == "ratio":
        monkeypatch.setitem(globals_, "MAX_COMPRESSION_RATIO", 1)
    elif problem == "count":
        monkeypatch.setitem(globals_, "MAX_MEMBERS", 0)
    elif problem == "member-size":
        monkeypatch.setitem(globals_, "MAX_MEMBER_BYTES", 10)
    elif problem == "archive-size":
        monkeypatch.setitem(globals_, "MAX_ARCHIVE_BYTES", 10)
    with pytest.raises(archive_scan["ArchiveError"]):
        list(archive_scan["zip_members"](bytes(raw)))


def test_forged_directory_count_is_rejected_before_zipfile_construction(archive_scan, monkeypatch):
    raw = bytearray(zipped([("first.txt", b"first"), ("second.txt", b"second")]))
    footer = raw.rfind(b"PK\x05\x06")
    struct.pack_into("<HH", raw, footer + 8, 1, 1)

    def unexpected_parser(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("Mismatched directory count reached the allocating ZIP parser")

    monkeypatch.setattr(zipfile, "ZipFile", unexpected_parser)
    with pytest.raises(archive_scan["ArchiveError"], match="zip_directory_mismatch"):
        list(archive_scan["zip_members"](bytes(raw)))


def test_utf8_chunks_cover_all_bytes_and_boundary_identifiers(archive_scan, monkeypatch):
    globals_ = archive_scan["text_chunks"].__globals__
    monkeypatch.setitem(globals_, "MAX_CHUNK_BYTES", 256)
    monkeypatch.setitem(globals_, "OVERLAP_CHARACTERS", 64)
    marker = "BOUNDARY_IDENTIFIER_1234567890"
    content = (("🦤" * 60) + marker + ("羽" * 120) + marker).encode()
    chunks = list(archive_scan["text_chunks"](content))
    reconstructed, previous = bytearray(), 0
    for start, end, chunk in chunks:
        assert len(chunk) <= 256
        chunk.decode("utf-8")
        assert start <= previous
        reconstructed.extend(chunk[previous - start :])
        previous = end
    assert bytes(reconstructed) == content
    assert sum(marker in chunk.decode() for _, _, chunk in chunks) >= 2


def test_actual_provider_invocation_uses_complete_isolated_snapshot(
    archive_scan, project, tmp_path
):
    root, base, head = project
    source_before = (root / "benchmark/evidence/changed.zip").read_bytes()
    trusted, revision = provider(tmp_path)
    result = archive_scan["scan"](
        root,
        trusted,
        revision,
        Path(sys.executable),
        Path("/unused/gitleaks"),
        base=base,
        head=head,
    )
    assert result["coverage_complete"] is True
    assert result["status"] == "scanned"
    assert result["chunk_count"] == 2 and result["files_scanned"] == 4
    assert result["scanners"]["privacy"]["files_scanned"] == 4
    assert result["scanners"]["secrets"]["finding_count"] == 0
    assert "DO_NOT_RELAY_PROVIDER_VALUES" not in json.dumps(result)
    assert result["archives"][0]["sha256"] == hashlib.sha256(source_before).hexdigest()
    member = result["archives"][0]["members"][0]
    assert "/data/example.json" in member["chunks"][0]["path"]
    assert "/data/example.json" in member["metadata"]["path"]
    assert (root / "benchmark/evidence/changed.zip").read_bytes() == source_before
    repeated = archive_scan["scan"](
        root,
        trusted,
        revision,
        Path(sys.executable),
        Path("/unused/gitleaks"),
        base=base,
        head=head,
    )
    assert result["snapshot_commit"] == repeated["snapshot_commit"]


@pytest.mark.parametrize(
    "changes",
    [
        {"coverage_complete": False},
        {"files_scanned": 0},
        {"files_selected": True},
        {"skipped_count": 1},
        {"skipped": [{"path": "unscanned", "reason": "binary"}]},
        {"status": "error"},
        {"blocking_findings": True},
    ],
)
def test_successful_process_with_partial_privacy_coverage_is_rejected(
    archive_scan, project, tmp_path, changes
):
    root, base, head = project
    trusted, revision = provider(tmp_path, privacy_changes=changes)
    with pytest.raises(archive_scan["ArchiveError"]):
        archive_scan["scan"](
            root,
            trusted,
            revision,
            Path(sys.executable),
            Path("/unused/gitleaks"),
            base=base,
            head=head,
        )


def test_secret_findings_block_even_when_privacy_is_clean(archive_scan, project, tmp_path):
    root, base, head = project
    trusted, revision = provider(
        tmp_path,
        secrets_changes={
            "status": "findings",
            "finding_count": 1,
            "detected_finding_count": 1,
        },
    )
    result = archive_scan["scan"](
        root,
        trusted,
        revision,
        Path(sys.executable),
        Path("/unused/gitleaks"),
        base=base,
        head=head,
    )
    assert result["status"] == "blocking_findings"
    assert result["coverage_complete"] is True
    assert result["member_paths_redacted"] is True
    assert "data/example.json" not in json.dumps(result)


def test_unicode_member_names_keep_data_sensitivity_and_are_redacted_when_blocked(
    archive_scan, project, tmp_path, monkeypatch
):
    root, base, _ = project
    name = "data/étiquette@example.invalid.txt"
    (root / "benchmark/evidence/changed.zip").write_bytes(zipped([(name, b"safe contents")]))
    head = commit(root)
    trusted, revision = provider(
        tmp_path,
        privacy_changes={"status": "blocking_findings", "blocking_findings": 1},
    )
    original = archive_scan["run_scanners"]
    captured = []

    def inspect(snapshot, *args):
        metadata = list(snapshot.rglob("*.privacy-metadata.json"))
        assert len(metadata) == 1
        assert "data" in metadata[0].parts
        text = metadata[0].read_text(encoding="utf-8")
        assert name in text and "\\u00e9" not in text
        value = json.loads(text)
        assert value["member_path_components"] == [
            "data",
            "étiquette@example.invalid.txt",
        ]
        assert value["archive_path_components"] == [
            "benchmark",
            "evidence",
            "changed.zip",
        ]
        captured.append(metadata[0].name)
        return original(snapshot, *args)

    monkeypatch.setitem(archive_scan["scan"].__globals__, "run_scanners", inspect)
    result = archive_scan["scan"](
        root,
        trusted,
        revision,
        Path(sys.executable),
        Path("/unused/gitleaks"),
        base=base,
        head=head,
    )
    assert captured
    assert result["status"] == "blocking_findings"
    assert name not in json.dumps(result, ensure_ascii=False)


def test_provider_mutation_is_rejected_before_execution(archive_scan, project, tmp_path):
    root, base, head = project
    trusted, revision = provider(tmp_path)
    (trusted / "scripts/privacy_scan.py").write_text("raise RuntimeError('must not execute')\n")
    with pytest.raises(archive_scan["ArchiveError"], match="provider_file_mismatch"):
        archive_scan["scan"](
            root,
            trusted,
            revision,
            Path(sys.executable),
            Path("/unused/gitleaks"),
            base=base,
            head=head,
        )


def test_cli_does_not_relay_malformed_provider_values(archive_scan, project, tmp_path, capsys):
    root, base, head = project
    trusted, revision = provider(tmp_path, malformed=True)
    output = tmp_path / "report.json"
    code = archive_scan["main"](
        [
            "--root",
            str(root),
            "--base",
            base,
            "--head",
            head,
            "--provider-root",
            str(trusted),
            "--provider-revision",
            revision,
            "--python",
            sys.executable,
            "--gitleaks",
            "/unused/gitleaks",
            "--output",
            str(output),
        ]
    )
    assert code == 2
    assert json.loads(output.read_text())["coverage_complete"] is False
    assert "DO_NOT_RELAY_PROVIDER_VALUES" not in output.read_text() + capsys.readouterr().out


def test_full_scope_does_not_skip_historical_binary_archive(archive_scan, project, tmp_path):
    root, _, head = project
    trusted, revision = provider(tmp_path)
    with pytest.raises(archive_scan["ArchiveError"], match="member_not_utf8"):
        archive_scan["scan"](
            root,
            trusted,
            revision,
            Path(sys.executable),
            Path("/unused/gitleaks"),
            head=head,
        )


def test_live_pinned_provider_blocks_email_only_member_filename(archive_scan, project):
    keys = ["PROVIDER", "REVISION", "PYTHON", "GITLEAKS"]
    values = [os.environ.get("PELICAN_PRIVACY_TEST_" + key) for key in keys]
    if not any(values):
        pytest.skip("Explicit qualified provider/runtime settings required for this live lane")
    assert all(values), "Supply all four qualified provider/runtime settings"
    provider_root, revision, python, binary = values
    root, base, _ = project
    canary = "archive-review-canary@example.com"
    (root / "benchmark/evidence/changed.zip").write_bytes(
        zipped([("data/" + canary, b"Synthetic filename-only detection control.\n")])
    )
    result = archive_scan["scan"](
        root,
        Path(provider_root),
        revision,
        Path(python),
        Path(binary),
        base=base,
        head=commit(root),
    )
    assert result["coverage_complete"] is True
    assert result["scanners"]["privacy"]["blocking_findings"] >= 1
    assert result["status"] == "blocking_findings"
    assert canary not in json.dumps(result, ensure_ascii=False)
