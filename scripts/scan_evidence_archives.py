#!/usr/bin/env python3
"""Scan changed text evidence ZIP members with the pinned privacy provider.

This supplementary lane covers the selected ZIP blobs, not every repository
artifact. Original blobs remain immutable; unsupported content fails closed.
"""

from __future__ import annotations

import argparse
import binascii
import hashlib
import io
import json
import os
import re
import shutil
import signal
import stat
import struct
import subprocess  # nosec B404 # Fixed argv for Git and verified provider tools; no shell.
import tempfile
import time
import zipfile
import zlib
from collections.abc import Iterator
from contextlib import suppress
from pathlib import Path, PurePosixPath
from typing import Any

MAX_ARCHIVES = 16
MAX_MEMBERS = 1024
MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_MEMBER_BYTES = 64 * 1024 * 1024
MAX_EXPANDED_ARCHIVE_BYTES = 128 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024
MAX_COMPRESSION_RATIO = 100
MAX_CHUNK_BYTES = 8 * 1024 * 1024
OVERLAP_CHARACTERS = 65536
MAX_REPORT_BYTES = 2 * 1024 * 1024
REVISION = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?\Z")
PROVIDER_FILES = (
    "scripts/privacy_scan.py",
    "scripts/secrets_scan.py",
    "privacy/gitleaks.toml",
    "privacy/reviewed-findings.json",
    "privacy/reviewed-privacy-findings.json",
)


class ArchiveError(Exception):
    """A fixed diagnostic code that never contains archive data or tool output."""

    def __init__(self, code: str, **diagnostic: Any) -> None:
        super().__init__(code)
        self.diagnostic = diagnostic


class SafeParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ArchiveError("invalid_arguments")


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def environment() -> dict[str, str]:
    result = {
        key: os.environ[key]
        for key in ("PATH", "SYSTEMROOT", "LANG", "LC_ALL", "TMPDIR", "TEMP", "TMP")
        if key in os.environ
    }
    result.update(
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_TERMINAL_PROMPT="0",
        GIT_OPTIONAL_LOCKS="0",
    )
    return result


def execute(
    command: list[str],
    root: Path,
    *,
    limit: int = MAX_REPORT_BYTES,
    timeout: float = 60,
    env: dict[str, str] | None = None,
) -> tuple[int, bytes]:
    """Bound and retain stdout privately; never relay stderr or matched values."""
    with tempfile.TemporaryFile() as output:
        # Arguments come from fixed operations and validated refs/paths; shell is disabled.
        process = subprocess.Popen(  # nosec B603
            command,
            cwd=root,
            env=environment() if env is None else env,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.DEVNULL,
            start_new_session=os.name == "posix",
        )
        started = time.monotonic()
        try:
            while process.poll() is None:
                if time.monotonic() - started >= timeout:
                    raise ArchiveError("process_timeout")
                if os.fstat(output.fileno()).st_size > limit:
                    raise ArchiveError("process_output_limit")
                with suppress(subprocess.TimeoutExpired):
                    process.wait(timeout=0.05)
        finally:
            with suppress(ProcessLookupError):
                if os.name == "posix":
                    os.killpg(process.pid, signal.SIGKILL)
                elif process.poll() is None:
                    process.kill()
            process.wait(timeout=5)
        if os.fstat(output.fileno()).st_size > limit:
            raise ArchiveError("process_output_limit")
        output.seek(0)
        return process.returncode, output.read(limit + 1)


def git(root: Path, *args: str, limit: int = MAX_REPORT_BYTES) -> bytes:
    binary = shutil.which("git")
    if binary is None:
        raise ArchiveError("git_unavailable")
    code, output = execute(
        [
            binary,
            "--no-pager",
            "--no-replace-objects",
            "-C",
            str(root),
            "-c",
            "core.hooksPath=" + os.devnull,
            "-c",
            "core.fsmonitor=false",
            *args,
        ],
        root,
        limit=limit,
    )
    if code:
        raise ArchiveError("git_operation_failed")
    return output


def resolve(root: Path, value: str, *, allow_head: bool = False) -> str:
    if not ((allow_head and value == "HEAD") or REVISION.fullmatch(value)):
        raise ArchiveError("invalid_revision")
    resolved = git(root, "rev-parse", "--verify", value + "^{commit}").decode().strip()
    if not REVISION.fullmatch(resolved):
        raise ArchiveError("invalid_commit")
    return resolved


def canonical_path(value: str) -> str:
    path = PurePosixPath(value)
    if (
        not value
        or not path.parts
        or len(value) > 512
        or path.is_absolute()
        or path.as_posix() != value
        or ".." in path.parts
        or any(part.casefold() == ".git" for part in path.parts)
        or "\\" in value
        or ":" in value
        or any(ord(char) < 32 or ord(char) == 127 for char in value)
    ):
        raise ArchiveError("unsafe_member_path")
    return value


def selected_archives(root: Path, base: str | None, head: str) -> list[dict[str, Any]]:
    changed = None
    if base is not None:
        changed = set(
            git(
                root,
                "diff-tree",
                "-r",
                "--no-commit-id",
                "--no-renames",
                "--name-only",
                "--diff-filter=ACMRT",
                "-z",
                base,
                head,
                "--",
                "benchmark/evidence",
            ).split(b"\0")
        )
    rows = git(root, "ls-tree", "-r", "-z", "--full-tree", head, "--", "benchmark/evidence")
    selected = []
    for row in rows.split(b"\0"):
        if not row:
            continue
        meta, raw_path = row.split(b"\t", 1)
        if changed is not None and raw_path not in changed:
            continue
        path = raw_path.decode("utf-8")
        if not path.casefold().endswith(".zip"):
            continue
        canonical_path(path)
        mode, kind, oid = meta.decode("ascii").split()
        if mode not in {"100644", "100755"} or kind != "blob" or not REVISION.fullmatch(oid):
            raise ArchiveError("unsupported_archive_git_mode")
        size = int(git(root, "cat-file", "-s", oid))
        if not 0 < size <= MAX_ARCHIVE_BYTES:
            raise ArchiveError("archive_size_limit")
        selected.append({"path": path, "blob": oid, "compressed_bytes": size})
        if len(selected) > MAX_ARCHIVES:
            raise ArchiveError("archive_count_limit")
    return selected


def zip_members(data: bytes) -> Iterator[tuple[str, bytes]]:
    """Read regular UTF-8 files; never use extract/extractall or execute members."""
    if len(data) > MAX_ARCHIVE_BYTES or not data.startswith(b"PK\x03\x04"):
        raise ArchiveError("invalid_zip")
    footer = data.rfind(b"PK\x05\x06", max(0, len(data) - 65557))
    if footer < 0 or len(data) - footer < 22:
        raise ArchiveError("invalid_zip_directory")
    _, disk, start_disk, disk_count, count, size, offset, comment = struct.unpack_from(
        "<4s4H2LH", data, footer
    )
    if (
        disk != 0
        or start_disk != 0
        or disk_count != count
        or not 1 <= count <= MAX_MEMBERS
        or offset + size != footer
        or comment != 0
        or footer + 22 != len(data)
    ):
        raise ArchiveError("unsupported_zip_directory")
    # Verify the bounded directory walk before ZipFile allocates its member records.
    cursor = offset
    for _ in range(count):
        if cursor + 46 > footer or data[cursor : cursor + 4] != b"PK\x01\x02":
            raise ArchiveError("invalid_zip_directory")
        name_len, extra_len, comment_len = struct.unpack_from("<3H", data, cursor + 28)
        cursor += 46 + name_len + extra_len + comment_len
        if cursor > footer:
            raise ArchiveError("invalid_zip_directory")
    if cursor != footer:
        raise ArchiveError("zip_directory_mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = archive.infolist()
        if len(infos) != count:
            raise ArchiveError("zip_directory_mismatch")
        names: set[str] = set()
        total = 0
        spans: list[tuple[int, int, zipfile.ZipInfo]] = []
        for info in infos:
            name = canonical_path(info.filename)
            if info.orig_filename != name:
                raise ArchiveError("unsafe_member_path")
            folded = name.casefold()
            if folded in names:
                raise ArchiveError("duplicate_member")
            names.add(folded)
            mode = info.external_attr >> 16
            if (
                info.is_dir()
                or stat.S_IFMT(mode) not in {0, stat.S_IFREG}
                or info.flag_bits & ~0x800
                or info.extra
                or info.comment
                or info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
                or name.casefold().endswith((".zip", ".tar", ".gz", ".xz", ".7z"))
            ):
                raise ArchiveError("unsupported_member_type")
            if (
                info.file_size > MAX_MEMBER_BYTES
                or info.file_size > max(1, info.compress_size) * MAX_COMPRESSION_RATIO
            ):
                raise ArchiveError("member_expansion_limit")
            total += info.file_size
            if total > MAX_EXPANDED_ARCHIVE_BYTES:
                raise ArchiveError("archive_expansion_limit")
            if not 0 <= info.header_offset <= offset - 30:
                raise ArchiveError("invalid_member_header")
            header = struct.unpack_from("<4s5H3L2H", data, info.header_offset)
            (
                signature,
                _,
                flags,
                compression,
                _,
                _,
                crc,
                compressed,
                expanded,
                name_len,
                extra_len,
            ) = header
            name_start = info.header_offset + 30
            start = name_start + name_len + extra_len
            end = start + info.compress_size
            if (
                signature != b"PK\x03\x04"
                or flags != info.flag_bits
                or compression != info.compress_type
                or crc != info.CRC
                or compressed != info.compress_size
                or expanded != info.file_size
                or extra_len != 0
                or end > offset
                or data[name_start : name_start + name_len].decode(
                    "utf-8" if flags & 0x800 else "cp437"
                )
                != name
            ):
                raise ArchiveError("member_header_mismatch")
            spans.append((start, end, info))
        # Reject hidden prefix/padding and overlapping or unclaimed compressed regions.
        previous = 0
        for _, end, info in sorted(spans, key=lambda span: span[2].header_offset):
            if info.header_offset != previous:
                raise ArchiveError("unclaimed_archive_bytes")
            previous = end
        if previous != offset:
            raise ArchiveError("unclaimed_archive_bytes")
        for start, end, info in spans:
            compressed = data[start:end]
            if info.compress_type == zipfile.ZIP_STORED:
                content = compressed
            else:
                decoder = zlib.decompressobj(-15)
                content = decoder.decompress(compressed, MAX_MEMBER_BYTES + 1)
                if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
                    raise ArchiveError("invalid_or_unbounded_deflate")
            if len(content) > MAX_MEMBER_BYTES:
                raise ArchiveError("member_expansion_limit")
            if len(content) != info.file_size:
                raise ArchiveError("member_size_mismatch")
            if binascii.crc32(content) & 0xFFFFFFFF != info.CRC:
                raise ArchiveError("member_crc_mismatch")
            try:
                text = content.decode("utf-8")
            except UnicodeError as error:
                raise ArchiveError("member_not_utf8") from error
            if any((ord(char) < 32 and char not in "\t\r\n") or ord(char) == 127 for char in text):
                raise ArchiveError("member_not_text")
            if content.startswith(b"version https://git-lfs.github.com/spec/v1\n"):
                raise ArchiveError("member_lfs_pointer")
            yield info.filename, content


def text_chunks(content: bytes) -> Iterator[tuple[int, int, bytes]]:
    """Preserve exact bytes with UTF-8 boundaries and a full recognizer-window overlap."""
    if len(content) <= MAX_CHUNK_BYTES:
        yield 0, len(content), content
        return
    start = 0
    while start < len(content):
        end = min(len(content), start + MAX_CHUNK_BYTES)
        while end < len(content) and content[end] & 0xC0 == 0x80:
            end -= 1
        chunk = content[start:end]
        text = chunk.decode("utf-8")
        yield start, end, chunk
        if end == len(content):
            break
        overlap = len(text[-OVERLAP_CHARACTERS:].encode("utf-8"))
        if overlap >= len(chunk):
            raise ArchiveError("chunk_overlap_does_not_progress")
        start = end - overlap


def verify_provider(root: Path, revision: str) -> dict[str, str]:
    if resolve(root, revision) != resolve(root, "HEAD", allow_head=True):
        raise ArchiveError("provider_revision_mismatch")
    hashes = {}
    for relative in PROVIDER_FILES:
        path = root / relative
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            raise ArchiveError("provider_symlink")
        expected = git(root, "show", revision + ":" + relative)
        with path.open("rb") as source:
            actual = source.read(MAX_REPORT_BYTES + 1)
        if actual != expected:
            raise ArchiveError("provider_file_mismatch")
        hashes[relative] = digest(actual)
    return hashes


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ArchiveError("duplicate_report_key")
        result[key] = value
    return result


def run_scanners(
    snapshot: Path, provider: Path, python: Path, gitleaks: Path, expected: int
) -> dict[str, Any]:
    reports = {}
    for kind, script, extra in (
        ("privacy", "privacy_scan.py", ["--profile", "repository"]),
        ("secrets", "secrets_scan.py", ["--binary", str(gitleaks), "--full-history"]),
    ):
        code, raw = execute(
            [
                str(python),
                "-I",
                str(provider / "scripts" / script),
                "--root",
                str(snapshot),
                *extra,
            ],
            snapshot,
            timeout=900,
        )
        try:
            report = json.loads(raw, object_pairs_hook=unique_object)
        except (ValueError, UnicodeError) as error:
            raise ArchiveError(
                "invalid_provider_report",
                scanner=kind,
                exit_code=code,
                report_sha256=digest(raw),
            ) from error
        if not isinstance(report, dict) or code not in {0, 1}:
            raise ArchiveError(
                "provider_scan_failed",
                scanner=kind,
                exit_code=code,
                report_sha256=digest(raw),
            )
        if kind == "privacy":
            if (
                report.get("engine") != "presidio"
                or report.get("profile") != "repository"
                or report.get("scope") != "tracked"
                or report.get("status")
                not in {
                    "no_supported_identifiers_detected",
                    "advisory_findings",
                    "reviewed_nonidentifiers",
                    "blocking_findings",
                }
                or report.get("coverage_complete") is not True
                or type(report.get("files_selected")) is not int
                or report["files_selected"] != expected
                or type(report.get("files_scanned")) is not int
                or report["files_scanned"] != expected
                or type(report.get("skipped_count")) is not int
                or report["skipped_count"] != 0
                or report.get("skipped") != []
                or report.get("skipped_omitted") != 0
            ):
                raise ArchiveError("privacy_coverage_incomplete")
            fields = (
                "files_selected",
                "files_scanned",
                "blocking_findings",
                "advisory_findings",
                "reviewed_nonidentifier_count",
            )
            if any(type(report.get(key)) is not int or report[key] < 0 for key in fields):
                raise ArchiveError("invalid_privacy_counts")
            if code != bool(report["blocking_findings"]):
                raise ArchiveError("privacy_exit_mismatch")
        else:
            if (
                report.get("scanner") != "gitleaks"
                or report.get("mode") != "full_history"
                or type(report.get("finding_count")) is not int
                or report["finding_count"] < 0
                or code != bool(report["finding_count"])
                or report.get("status") not in {"clean", "findings", "reviewed_nonsecret"}
            ):
                raise ArchiveError("invalid_secrets_report")
            fields = ("finding_count", "detected_finding_count", "reviewed_nonsecret_count")
            if any(type(report.get(key)) is not int or report[key] < 0 for key in fields):
                raise ArchiveError("invalid_secrets_counts")
            if (
                report["detected_finding_count"]
                != report["finding_count"] + report["reviewed_nonsecret_count"]
            ):
                raise ArchiveError("invalid_secrets_counts")
        reports[kind] = {
            "exit_code": code,
            "report_sha256": digest(raw),
            **{key: report[key] for key in fields},
        }
    return reports


def scan(
    root: Path,
    provider: Path,
    provider_revision: str,
    python: Path,
    gitleaks: Path,
    *,
    base: str | None = None,
    head: str = "HEAD",
) -> dict[str, Any]:
    root, provider = root.resolve(strict=True), provider.resolve(strict=True)
    head = resolve(root, head, allow_head=True)
    base = resolve(root, base) if base is not None else None
    provider_hashes = verify_provider(provider, provider_revision)
    archives = selected_archives(root, base, head)
    result: dict[str, Any] = {
        "schema_version": 1,
        "kind": "text-evidence-archive-privacy-scan",
        "runner_sha256": digest(Path(__file__).read_bytes()),
        "scope": "changed-evidence-zips" if base else "tracked-evidence-zips",
        "base": base,
        "head": head,
        "provider_revision": provider_revision,
        "provider_sha256": provider_hashes,
        "archives": archives,
        "coverage_complete": False,
        "limitations": [
            "Only the selected benchmark/evidence ZIP blobs are covered; other binary and historical artifacts remain separate.",
            "Privacy and secret recognizers retain the pinned provider's detection and probabilistic limitations.",
        ],
    }
    if not archives:
        result.update(status="no_selected_archives", coverage_complete=True, files_scanned=0)
        return result
    with tempfile.TemporaryDirectory(prefix="pelican-evidence-privacy-") as directory:
        snapshot = Path(directory)
        total, file_count, chunk_count = 0, 0, 0
        for archive in archives:
            raw = git(root, "cat-file", "blob", archive["blob"], limit=MAX_ARCHIVE_BYTES)
            if len(raw) != archive["compressed_bytes"]:
                raise ArchiveError("archive_blob_size_mismatch")
            archive.update(sha256=digest(raw), members=[])
            for name, content in zip_members(raw):
                total += len(content)
                if total > MAX_TOTAL_BYTES:
                    raise ArchiveError("total_expansion_limit")
                member = {
                    "path": name,
                    "bytes": len(content),
                    "sha256": digest(content),
                    "chunks": [],
                }
                archive["members"].append(member)
                for index, (start, end, chunk) in enumerate(text_chunks(content)):
                    relative = f"archives/{archive['path']}/{name}.part-{index:04d}.txt"
                    target = snapshot / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open("xb") as output:
                        output.write(chunk)
                    member["chunks"].append(
                        {
                            "path": relative,
                            "start": start,
                            "end": end,
                            "bytes": len(chunk),
                            "sha256": digest(chunk),
                        }
                    )
                    file_count += 1
                    chunk_count += 1
                # Scan member names as actual UTF-8 with their original directory sensitivity.
                metadata_path = f"archives/{archive['path']}/{name}.privacy-metadata.json"
                manifest = json.dumps(
                    {
                        "archive": archive["path"],
                        "archive_path_components": list(PurePosixPath(archive["path"]).parts),
                        "archive_sha256": archive["sha256"],
                        "member": member,
                        # Full paths can defeat the upstream email validator; scan each
                        # original literal component independently under the same policy.
                        "member_path_components": list(PurePosixPath(name).parts),
                    },
                    ensure_ascii=False,
                    sort_keys=True,
                ).encode("utf-8")
                if len(manifest) > MAX_CHUNK_BYTES:
                    raise ArchiveError("manifest_size_limit")
                with (snapshot / metadata_path).open("xb") as output:
                    output.write(manifest)
                member["metadata"] = {
                    "path": metadata_path,
                    "sha256": digest(manifest),
                    "bytes": len(manifest),
                }
                file_count += 1
        result["chunk_count"] = chunk_count
        git(snapshot, "init", "-q")
        git(snapshot, "add", "--force", "--all", "--", "archives")
        # This commit is only a deterministic scanner transport, not a project commit.
        binary = shutil.which("git")
        code, _ = execute(
            [
                str(binary),
                "-c",
                "core.hooksPath=" + os.devnull,
                "-c",
                "commit.gpgsign=false",
                "-c",
                "user.name=Evidence archive scanner",
                "-c",
                "user.email=archive-scan@example.invalid",
                "commit",
                "-qm",
                "Immutable text archive scan snapshot",
            ],
            snapshot,
            env=environment()
            | {
                "GIT_AUTHOR_DATE": "2000-01-01T00:00:00Z",
                "GIT_COMMITTER_DATE": "2000-01-01T00:00:00Z",
            },
        )
        if code:
            raise ArchiveError("snapshot_commit_failed")
        result["snapshot_commit"] = resolve(snapshot, "HEAD", allow_head=True)
        result["scanners"] = run_scanners(snapshot, provider, python, gitleaks, file_count)
        # Recheck the provider files after execution before accepting its reports.
        if verify_provider(provider, provider_revision) != provider_hashes:
            raise ArchiveError("provider_changed_during_scan")
        if digest(Path(__file__).read_bytes()) != result["runner_sha256"]:
            raise ArchiveError("runner_changed_during_scan")
    blocked = any(report["exit_code"] for report in result["scanners"].values())
    result.update(
        status="blocking_findings" if blocked else "scanned",
        coverage_complete=True,
        files_scanned=file_count,
        uncompressed_bytes=total,
        overlap_characters=OVERLAP_CHARACTERS,
        max_chunk_bytes=MAX_CHUNK_BYTES,
    )
    if blocked:
        # Member names may themselves be the blocked identifiers; never relay them.
        for archive in archives:
            for entry in [
                archive,
                *archive["members"],
                *(chunk for member in archive["members"] for chunk in member["chunks"]),
                *(member["metadata"] for member in archive["members"]),
            ]:
                entry["path_sha256"] = digest(entry["path"].encode("utf-8"))
                entry["path"] = "<redacted: blocking scan>"
        result["member_paths_redacted"] = True
    return result


def main(argv: list[str] | None = None) -> int:
    parser = SafeParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--provider-root", type=Path, required=True)
    parser.add_argument("--provider-revision", required=True)
    parser.add_argument("--python", type=Path, required=True)
    parser.add_argument("--gitleaks", type=Path, required=True)
    parser.add_argument("--base")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--output", type=Path, required=True)
    args = None
    try:
        args = parser.parse_args(argv)
        result = scan(
            args.root,
            args.provider_root,
            args.provider_revision,
            args.python.absolute(),
            args.gitleaks.absolute(),
            base=args.base,
            head=args.head,
        )
        code = 1 if result["status"] == "blocking_findings" else 0
    except (
        Exception
    ) as error:  # Never echo archive data, scanner output or arbitrary exception messages.
        result = {
            "schema_version": 1,
            "kind": "text-evidence-archive-privacy-scan",
            "status": "error",
            "coverage_complete": False,
            "error": str(error) if isinstance(error, ArchiveError) else "archive_scan_failed",
            "diagnostic": error.diagnostic if isinstance(error, ArchiveError) else {},
        }
        code = 2
    if args is not None:
        try:
            with args.output.open("x", encoding="utf-8") as output:
                output.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
        except OSError:
            result = {
                "status": "error",
                "coverage_complete": False,
                "error": "report_write_failed",
            }
            code = 2
    print(
        json.dumps(
            {
                key: result[key]
                for key in ("status", "coverage_complete", "error", "files_scanned")
                if key in result
            },
            sort_keys=True,
        )
    )
    return code


if __name__ == "__main__":
    raise SystemExit(main())
