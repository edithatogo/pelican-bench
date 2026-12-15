"""Opt-in local recovery and managed-copy erasure for the synthetic V2 study service.

This extension grants no identity, participant-collection or public-host authority.
Existing V2 stores and interfaces are unchanged. Operations stores have a separate
authenticated profile and require an independently retained anchor on reopening.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import stat
import time
import uuid
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any, cast

from .human_collection_v2 import SCHEMA_VERSION, ConsentDocument, HumanCollectionV2, SessionGrant
from .human_study_exchange import validate_human_calibration_returns
from .io import canonical_json

OPERATIONS_PROFILE = "pelicanbench.human-collection-operations.v2"
MAX_COPY_BYTES = 128 * 1024 * 1024
MAX_TOTAL_COPY_BYTES = 256 * 1024 * 1024
MAX_COPY_FILES = 32
MAX_COPY_RECORDS = 512
MAX_JOURNAL_RECORDS = 8192
MAX_JOURNAL_RECORD_BYTES = 8192
_COPY_NAME = re.compile(r"([0-9a-f]{32})-([0-9a-f]{32})\.(json|sqlite3)")
_SUFFIXES = {"export": "json", "backup": "sqlite3"}
_OPERATIONS_SCHEMA = (
    "CREATE TABLE managed_copies ("
    "copy_id TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('export','backup')), "
    "sha256 TEXT NOT NULL, byte_length INTEGER NOT NULL, "
    "state TEXT NOT NULL CHECK(state IN ('active','erase_pending','erased')), "
    "created_at INTEGER NOT NULL)",
    "CREATE TABLE managed_copy_subjects ("
    "copy_id TEXT NOT NULL REFERENCES managed_copies ON DELETE CASCADE, "
    "subject_tag TEXT NOT NULL, PRIMARY KEY(copy_id,subject_tag))",
)
_OPERATIONS_QUERIES = (
    "SELECT * FROM managed_copies ORDER BY copy_id",
    "SELECT * FROM managed_copy_subjects ORDER BY copy_id,subject_tag",
)


class HumanCollectionOperationsV2(HumanCollectionV2):
    """Explicit operator recovery and privately managed local copy lifecycle.

    The process, keys and filesystem owner retain the original trusted boundary.
    Reopening requires a separately retained checkpoint and an authenticated
    forward journal. There is no restore or automatic legacy-store migration.
    """

    def __init__(
        self,
        *,
        directory: str | Path,
        bundle_directory: str | Path,
        expected_manifest_hash: str,
        consent: ConsentDocument,
        server_key: bytes,
        pseudonym_key: bytes,
        operator_token: str,
        clock: Callable[[], float] = time.time,
        expected_anchor: Mapping[str, Any] | None = None,
        _create: bool = False,
    ) -> None:
        if not _create and expected_anchor is None:
            raise PermissionError("an independently retained operations anchor is required")
        self._operations_installing = _create
        self._verified_anchor = dict(expected_anchor) if expected_anchor is not None else None
        super().__init__(
            directory=directory,
            bundle_directory=bundle_directory,
            expected_manifest_hash=expected_manifest_hash,
            consent=consent,
            server_key=server_key,
            pseudonym_key=pseudonym_key,
            operator_token=operator_token,
            clock=clock,
            _create=_create,
        )
        if _create:
            # A newly created empty store is converted atomically. Existing stores
            # are never admitted through this path or silently migrated.
            with super()._transaction() as connection:
                for statement in _OPERATIONS_SCHEMA:
                    connection.execute(statement)
                self._configuration["operations_profile"] = OPERATIONS_PROFILE
                self._configuration["operations_journal_revision"] = 1
                self._operations_installing = False
                payload = canonical_json(
                    {
                        "configuration": self._configuration,
                        "schema_hash": self._schema_hash(connection),
                    }
                )
                connection.execute(
                    "UPDATE configuration SET payload=?,authentication=?",
                    (payload, self._mac("configuration", payload)),
                )
                self._append_event(
                    connection, "operations-enabled", {"profile": OPERATIONS_PROFILE}, self._now()
                )
            with super()._transaction() as connection:
                self._initialize_journal(self._audit(connection, None))
            self._reconcile_copies()

    @property
    def copies_directory(self) -> Path:
        return self.directory / "managed-copies"

    @property
    def recovery_directory(self) -> Path:
        """Private forward checkpoints outside SQLite and managed backup scope."""
        return self.directory.with_name(self.directory.name + "-operations-journal")

    def _state_hmac(self, connection: sqlite3.Connection) -> str:
        base = super()._state_hmac(connection)
        if self._operations_installing:
            return base
        digest = hmac.new(
            self._server_key, b"study-operations-state-v2\0" + base.encode(), hashlib.sha256
        )
        for query in _OPERATIONS_QUERIES:
            digest.update(query.encode() + b"\0")
            for row in connection.execute(query):
                encoded = canonical_json(list(row)).encode()
                digest.update(len(encoded).to_bytes(8, "big"))
                digest.update(encoded)
        return digest.hexdigest()

    @contextmanager
    def _transaction(self, *, withdrawal: bool = False) -> Generator[sqlite3.Connection]:
        if self._operations_installing:
            with super()._transaction(withdrawal=withdrawal) as connection:
                yield connection
            return
        self._configuration["operations_profile"] = OPERATIONS_PROFILE
        self._configuration["operations_journal_revision"] = 1
        # An already authorized withdrawal can still remove active payloads if a
        # managed file is damaged. Its committed erasure intent remains pending.
        if not withdrawal:
            self._reconcile_copies()
        with self._operations_transaction(withdrawal=withdrawal) as connection:
            try:
                yield connection
            except BaseException:
                # The owning transaction rolls back; no success intent is queued.
                raise
            else:
                self._queue_withdrawn_copies(connection)
        # This is deliberately after COMMIT: a crash cannot roll back the intent
        # after external file deletion. Repeating pending deletion is idempotent.
        self._reconcile_copies()

    @contextmanager
    def _operations_transaction(self, *, withdrawal: bool = False) -> Generator[sqlite3.Connection]:
        # The base transaction holds the same SQLite writer lock for journal
        # validation, mutation, checkpoint publication and the subsequent COMMIT.
        with super()._transaction(withdrawal=withdrawal) as connection:
            before = self._audit(connection, None)
            history = self._journal_history()
            if before != history[-1]["after"]:
                raise PermissionError("store differs from the retained anchor journal")
            if self._verified_anchor is not None and not any(
                record["after"] == self._verified_anchor for record in history
            ):
                raise PermissionError("independent anchor is absent from the recovery journal")
            # Retain the newest committed checkpoint observed by this instance.
            # Updating it under the writer lock serializes concurrent callers and
            # prevents a later operation from forgetting an independently held
            # or already verified newer state when both local artifacts roll back.
            self._verified_anchor = before
            try:
                yield connection
            except BaseException:
                raise
            else:
                after = self._audit(connection, None)
                if after != before:
                    # A complete fsynced record precedes SQLite COMMIT. If COMMIT
                    # does not occur, the resulting mismatch is refused; it is
                    # never treated as permission to adopt or roll back a store.
                    self._append_journal(history, before, after)

    def operations_checkpoint(self, operator_token: str) -> dict[str, Any]:
        """Inspect committed state without bypassing integrity or erasing files.

        This remains available for an authorized operator when filesystem cleanup
        is pending. Retain the result independently before a planned restart.
        """
        self._require_operator(operator_token)
        with self._operations_transaction() as connection:
            return self._audit(connection, None)

    def _journal_context(self) -> dict[str, str]:
        return {
            "profile": OPERATIONS_PROFILE,
            "manifest_hash": self._manifest_hash,
            "store_binding": self._mac("operations-journal-store", str(self.directory)),
        }

    def _journal_record(
        self,
        sequence: int,
        previous: str | None,
        before: Mapping[str, Any] | None,
        after: Mapping[str, Any],
    ) -> dict[str, Any]:
        record = {
            "sequence": sequence,
            "context": self._journal_context(),
            "previous": previous,
            "before": before,
            "after": after,
        }
        return {
            **record,
            "authentication": self._mac("operations-anchor-journal", canonical_json(record)),
        }

    def _write_journal_record(self, record: Mapping[str, Any]) -> None:
        payload = (canonical_json(record) + "\n").encode()
        if len(payload) > MAX_JOURNAL_RECORD_BYTES:
            raise PermissionError("operations anchor journal record exceeds its bound")
        with self._private_directory_fd(self.recovery_directory) as directory:
            descriptor = os.open(
                f"{record['sequence']:08d}.json",
                os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                0o600,
                dir_fd=directory,
            )
            try:
                offset = 0
                while offset < len(payload):
                    written = os.write(descriptor, payload[offset:])
                    if written <= 0:
                        raise OSError("operations anchor journal write did not progress")
                    offset += written
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
            os.fsync(directory)

    def _initialize_journal(self, anchor: Mapping[str, Any]) -> None:
        try:
            self.recovery_directory.mkdir(mode=0o700)
        except OSError:
            raise PermissionError("a new private recovery journal is required") from None
        self._write_journal_record(self._journal_record(0, None, None, anchor))

    def _journal_history(self) -> list[dict[str, Any]]:
        history: list[dict[str, Any]] = []
        previous: str | None = None
        with self._private_directory_fd(self.recovery_directory) as descriptor:
            names: list[str] = []
            with os.scandir(descriptor) as entries:
                for entry in entries:
                    names.append(entry.name)
                    if len(names) > MAX_JOURNAL_RECORDS:
                        raise PermissionError("operations anchor journal exceeds its bound")
            if not names or sorted(names) != [f"{index:08d}.json" for index in range(len(names))]:
                raise PermissionError("operations anchor journal sequence is damaged")
            for index, name in enumerate(sorted(names)):
                payload, _ = self._read_copy(descriptor, name, maximum=MAX_JOURNAL_RECORD_BYTES)
                try:
                    decoded = json.loads(payload)
                except (UnicodeDecodeError, json.JSONDecodeError):
                    raise PermissionError("operations anchor journal is malformed") from None
                if not isinstance(decoded, dict):
                    raise PermissionError("operations anchor journal record must be an object")
                record = cast(dict[str, Any], decoded)
                if set(record) != {
                    "sequence",
                    "context",
                    "previous",
                    "before",
                    "after",
                    "authentication",
                }:
                    raise PermissionError("operations anchor journal fields are invalid")
                authentication = record["authentication"]
                unsigned = {key: value for key, value in record.items() if key != "authentication"}
                if (
                    type(record["sequence"]) is not int
                    or record["sequence"] != index
                    or record["context"] != self._journal_context()
                    or record["previous"] != previous
                    or record["before"] != (history[-1]["after"] if history else None)
                    or not isinstance(record["after"], dict)
                    or not isinstance(authentication, str)
                    or re.fullmatch(r"[0-9a-f]{64}", authentication) is None
                    or not hmac.compare_digest(
                        authentication,
                        self._mac("operations-anchor-journal", canonical_json(unsigned)),
                    )
                    or payload != (canonical_json(record) + "\n").encode()
                ):
                    raise PermissionError("operations anchor journal does not authenticate")
                history.append(record)
                previous = "sha256:" + hashlib.sha256(payload).hexdigest()
        return history

    def _append_journal(
        self,
        history: list[dict[str, Any]],
        before: Mapping[str, Any],
        after: Mapping[str, Any],
    ) -> None:
        if len(history) >= MAX_JOURNAL_RECORDS:
            raise PermissionError("operations anchor journal capacity reached")
        previous = (
            "sha256:" + hashlib.sha256((canonical_json(history[-1]) + "\n").encode()).hexdigest()
        )
        self._write_journal_record(self._journal_record(len(history), previous, before, after))

    def _subject(self, participant_reference: str) -> str:
        try:
            reference = uuid.UUID(participant_reference)
        except (ValueError, AttributeError, TypeError):
            raise ValueError("participant reference must be a canonical random UUID") from None
        if str(reference) != participant_reference or reference.version != 4:
            raise ValueError("participant reference must be a canonical random UUID")
        return hmac.new(
            self._pseudonym_key,
            (self._plan["study_id"] + "\0" + participant_reference).encode(),
            hashlib.sha256,
        ).hexdigest()

    def _known_subject(self, connection: sqlite3.Connection, rater: str) -> None:
        if (
            connection.execute("SELECT 1 FROM participants WHERE rater_hash=?", (rater,)).fetchone()
            is None
            or connection.execute(
                "SELECT 1 FROM revoked_subjects WHERE subject_tag=?",
                (self._mac("revoked-subject", rater),),
            ).fetchone()
        ):
            raise PermissionError("recovery requires a current nonwithdrawn enrollment")

    def reissue_invitation(self, operator_token: str, *, participant_reference: str) -> str:
        """Rotate a pre-consent invitation after separate operator identity checking."""
        self._require_operator(operator_token)
        rater, token, now = (
            self._subject(participant_reference),
            secrets.token_urlsafe(32),
            self._now(),
        )
        with self._transaction() as connection:
            self._known_subject(connection, rater)
            if connection.execute("SELECT 1 FROM consents WHERE rater_hash=?", (rater,)).fetchone():
                raise PermissionError("existing consent requires grant recovery")
            connection.execute("DELETE FROM invitations WHERE rater_hash=?", (rater,))
            connection.execute(
                "INSERT INTO invitations VALUES (?,?,?,?)",
                (
                    self._capability("invitation", token),
                    rater,
                    now,
                    now + self._consent.invitation_seconds,
                ),
            )
            self._append_event(connection, "invitation-reissued", {"rater": rater}, now)
        return token

    def recover_grant(self, operator_token: str, *, participant_reference: str) -> SessionGrant:
        """Replace lost or expired grants without extending the consent deadline."""
        self._require_operator(operator_token)
        rater, now = self._subject(participant_reference), self._now()
        session, withdrawal = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        with self._transaction() as connection:
            self._known_subject(connection, rater)
            consent = connection.execute(
                "SELECT * FROM consents WHERE rater_hash=?", (rater,)
            ).fetchone()
            if (
                consent is None
                or consent["version"] != self._consent.version
                or consent["document_hash"] != self._consent.sha256
                or not consent["accepted_at"] <= now < consent["withdrawal_deadline"]
            ):
                raise PermissionError(
                    "recovery requires current consent within its original window"
                )
            deadline = int(consent["withdrawal_deadline"])
            expires = min(now + self._consent.session_seconds, deadline)
            connection.execute("DELETE FROM sessions WHERE rater_hash=?", (rater,))
            connection.execute("DELETE FROM withdrawal_capabilities WHERE rater_hash=?", (rater,))
            connection.execute(
                "INSERT INTO sessions VALUES (?,?,?,?,?)",
                (self._capability("session", session), rater, now, now, expires),
            )
            connection.execute(
                "INSERT INTO withdrawal_capabilities VALUES (?,?,?,?)",
                (self._capability("withdrawal", withdrawal), rater, now, deadline),
            )
            self._append_event(
                connection,
                "grants-recovered",
                {"rater": rater, "expires_at": expires, "withdrawal_deadline": deadline},
                now,
            )
        return SessionGrant(session, withdrawal, expires, deadline)

    @contextmanager
    def _private_directory_fd(self, path: Path) -> Generator[int]:
        descriptor: int | None = None
        try:
            if path.resolve() != path:
                raise PermissionError("operations directory must not contain symlinks")
            descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            details = os.fstat(descriptor)
            if details.st_uid != os.getuid() or details.st_mode & 0o077:
                raise PermissionError("operations directory must be owner-only")
            yield descriptor
        except OSError:
            raise PermissionError("operations directory or operation is unsafe") from None
        finally:
            if descriptor is not None:
                os.close(descriptor)

    @contextmanager
    def _copies_fd(self) -> Generator[int]:
        with self._private_directory_fd(self.copies_directory) as descriptor:
            yield descriptor

    def _ensure_copies_directory(self) -> None:
        try:
            self.copies_directory.mkdir(mode=0o700)
        except FileExistsError:
            pass
        except OSError:
            raise PermissionError("managed copy directory cannot be created safely") from None
        with self._copies_fd():
            pass

    def _copy_name(self, copy_id: object, kind: str) -> str:
        if not isinstance(copy_id, str) or re.fullmatch(r"[0-9a-f]{32}", copy_id) is None:
            raise ValueError("managed copy identifier must be canonical")
        if kind not in _SUFFIXES:
            raise ValueError("managed copy kind is unsupported")
        signature = self._mac("managed-copy-name", kind + "\0" + copy_id)[:32]
        return f"{copy_id}-{signature}.{_SUFFIXES[kind]}"

    def _copy_identity(self, name: str) -> tuple[str, str]:
        matched = _COPY_NAME.fullmatch(name)
        if matched is None:
            raise PermissionError("unexpected file in managed copy directory")
        copy_id, _, suffix = matched.groups()
        kind = "export" if suffix == "json" else "backup"
        if not hmac.compare_digest(name, self._copy_name(copy_id, kind)):
            raise PermissionError("unowned filename in managed copy directory")
        return copy_id, kind

    @staticmethod
    def _file_details(details: os.stat_result, *, maximum: int | None = None) -> None:
        if (
            not stat.S_ISREG(details.st_mode)
            or details.st_uid != os.getuid()
            or details.st_mode & 0o077
            or details.st_nlink != 1
            or not 0 <= details.st_size <= (MAX_COPY_BYTES if maximum is None else maximum)
        ):
            raise PermissionError("managed copy must be a bounded owner-only regular file")

    def _read_copy(
        self, descriptor: int, name: str, *, maximum: int | None = None
    ) -> tuple[bytes, os.stat_result]:
        file_descriptor: int | None = None
        try:
            file_descriptor = os.open(
                name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=descriptor
            )
            before = os.fstat(file_descriptor)
            self._file_details(before, maximum=maximum)
            with os.fdopen(file_descriptor, "rb", closefd=False) as source:
                payload = source.read((MAX_COPY_BYTES if maximum is None else maximum) + 1)
            after = os.fstat(file_descriptor)
            self._file_details(after, maximum=maximum)
            if (before.st_dev, before.st_ino, before.st_size) != (
                after.st_dev,
                after.st_ino,
                after.st_size,
            ) or len(payload) != before.st_size:
                raise PermissionError("managed copy changed during inspection")
            return payload, before
        except OSError:
            raise PermissionError("managed copy cannot be inspected safely") from None
        finally:
            if file_descriptor is not None:
                os.close(file_descriptor)

    @staticmethod
    def _records(connection: sqlite3.Connection) -> dict[str, dict[str, Any]]:
        return {
            str(row["copy_id"]): dict(row)
            for row in connection.execute("SELECT * FROM managed_copies ORDER BY copy_id")
        }

    def _queue_withdrawn_copies(self, connection: sqlite3.Connection) -> None:
        identifiers = [
            str(row[0])
            for row in connection.execute(
                "SELECT DISTINCT copies.copy_id FROM managed_copies AS copies "
                "JOIN managed_copy_subjects AS subjects USING(copy_id) "
                "JOIN revoked_subjects ON subjects.subject_tag=revoked_subjects.subject_tag "
                "WHERE copies.state='active' ORDER BY copies.copy_id"
            )
        ]
        if identifiers:
            connection.executemany(
                "UPDATE managed_copies SET state='erase_pending' WHERE copy_id=?",
                [(identifier,) for identifier in identifiers],
            )
            self._append_event(
                connection, "managed-erasure-queued", {"copies": identifiers}, self._now()
            )

    def _inspect_inventory(self, connection: sqlite3.Connection) -> None:
        self._ensure_copies_directory()
        records = self._records(connection)
        if len(records) > MAX_COPY_RECORDS:
            raise PermissionError("managed copy inventory exceeds its bound")
        with self._copies_fd() as descriptor:
            with os.scandir(descriptor) as entries:
                names = sorted(entry.name for entry in entries)
            if len(names) > MAX_COPY_FILES:
                raise PermissionError("managed copy directory exceeds its bound")
            for name in names:
                copy_id, kind = self._copy_identity(name)
                self._file_details(os.stat(name, dir_fd=descriptor, follow_symlinks=False))
                record = records.get(copy_id)
                if record is None:
                    if len(records) >= MAX_COPY_RECORDS:
                        raise PermissionError("managed copy inventory exceeds its bound")
                    payload, _ = self._read_copy(descriptor, name)
                    record = {
                        "copy_id": copy_id,
                        "kind": kind,
                        "sha256": "sha256:" + hashlib.sha256(payload).hexdigest(),
                        "byte_length": len(payload),
                        "state": "erase_pending",
                        "created_at": self._now(),
                    }
                    connection.execute(
                        "INSERT INTO managed_copies VALUES (?,?,?,?,?,?)", tuple(record.values())
                    )
                    records[copy_id] = record
                    self._append_event(
                        connection, "managed-orphan-queued", {"copy_id": copy_id}, self._now()
                    )
                elif name != self._copy_name(copy_id, str(record["kind"])):
                    raise PermissionError("managed copy kind differs from its inventory")
                elif record["state"] == "erased":
                    connection.execute(
                        "UPDATE managed_copies SET state='erase_pending' WHERE copy_id=?",
                        (copy_id,),
                    )
                    self._append_event(
                        connection, "managed-replay-queued", {"copy_id": copy_id}, self._now()
                    )
            for copy_id, record in records.items():
                if (
                    record["state"] == "active"
                    and self._copy_name(copy_id, str(record["kind"])) not in names
                ):
                    raise PermissionError(
                        "registered copy is missing; authenticated erasure required"
                    )

    def _delete_registered_copy(self, record: Mapping[str, Any]) -> None:
        name = self._copy_name(str(record["copy_id"]), str(record["kind"]))
        with self._copies_fd() as descriptor:
            try:
                os.stat(name, dir_fd=descriptor, follow_symlinks=False)
            except FileNotFoundError:
                return
            payload, original = self._read_copy(descriptor, name)
            current = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
            self._file_details(current)
            if (
                len(payload) != record["byte_length"]
                or "sha256:" + hashlib.sha256(payload).hexdigest() != record["sha256"]
                or (original.st_dev, original.st_ino) != (current.st_dev, current.st_ino)
            ):
                raise PermissionError("managed copy identity changed; erasure remains pending")
            os.unlink(name, dir_fd=descriptor)
            os.fsync(descriptor)

    def _reconcile_copies(self) -> None:
        # Inspection and intent registration commit before the first unlink.
        with self._operations_transaction() as connection:
            self._inspect_inventory(connection)
            self._queue_withdrawn_copies(connection)
        with self._operations_transaction() as connection:
            pending = [
                dict(row)
                for row in connection.execute(
                    "SELECT * FROM managed_copies WHERE state='erase_pending' ORDER BY copy_id"
                )
            ]
            for record in pending:
                self._delete_registered_copy(record)
                connection.execute(
                    "UPDATE managed_copies SET state='erased' WHERE copy_id=?", (record["copy_id"],)
                )
                self._append_event(
                    connection,
                    "managed-copy-erased",
                    {"copy_id": record["copy_id"], "sha256": record["sha256"]},
                    self._now(),
                )

    def _export_snapshot(self, connection: sqlite3.Connection) -> dict[str, Any]:
        rows = [
            json.loads(row[0])
            for row in connection.execute("SELECT record FROM responses ORDER BY sequence")
        ]
        validation = (
            validate_human_calibration_returns(
                rows, bundle_directory=self._bundle, expected_manifest_hash=self._manifest_hash
            )
            if rows
            else {"valid": True, "complete": False, "records_received": 0}
        )
        return {
            "schema_version": SCHEMA_VERSION,
            "preparation_manifest_hash": self._manifest_hash,
            "rows": rows,
            "validation": validation,
            "collection_authorized": False,
            "empirical_release_claim_permitted": False,
            "evidence_level": "E2",
        }

    def create_managed_copy(self, operator_token: str, *, kind: str) -> dict[str, Any]:
        """Create a registered private export or backup without a restore capability."""
        self._require_operator(operator_token)
        if kind not in _SUFFIXES:
            raise ValueError("managed copy kind is unsupported")
        copy_id = uuid.uuid4().hex
        filename = self._copy_name(copy_id, kind)
        with self._transaction() as connection:
            records = self._records(connection)
            active = [record for record in records.values() if record["state"] != "erased"]
            if len(records) >= MAX_COPY_RECORDS or len(active) >= MAX_COPY_FILES:
                raise ValueError("managed copy capacity reached")
            if kind == "export":
                snapshot = self._export_snapshot(connection)
                payload = (canonical_json(snapshot) + "\n").encode()
                raters = {str(row["rater_hash"]) for row in snapshot["rows"]}
            else:
                pages = int(connection.execute("PRAGMA page_count").fetchone()[0])
                page_size = int(connection.execute("PRAGMA page_size").fetchone()[0])
                if pages * page_size > MAX_COPY_BYTES:
                    raise ValueError("managed backup exceeds its bound")
                payload = connection.serialize()
                raters = {
                    str(row[0]) for row in connection.execute("SELECT rater_hash FROM participants")
                }
            if (
                not 0 < len(payload) <= MAX_COPY_BYTES
                or sum(int(record["byte_length"]) for record in active) + len(payload)
                > MAX_TOTAL_COPY_BYTES
            ):
                raise ValueError("managed copy byte budget exceeded")
            with self._copies_fd() as descriptor:
                output_descriptor = os.open(
                    filename,
                    os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                    0o600,
                    dir_fd=descriptor,
                )
                with os.fdopen(output_descriptor, "wb") as output:
                    output.write(payload)
                    output.flush()
                    os.fsync(output.fileno())
                os.fsync(descriptor)
            record = {
                "copy_id": copy_id,
                "kind": kind,
                "sha256": "sha256:" + hashlib.sha256(payload).hexdigest(),
                "byte_length": len(payload),
                "state": "active",
                "created_at": self._now(),
            }
            connection.execute(
                "INSERT INTO managed_copies VALUES (?,?,?,?,?,?)", tuple(record.values())
            )
            connection.executemany(
                "INSERT INTO managed_copy_subjects VALUES (?,?)",
                [(copy_id, self._mac("revoked-subject", rater)) for rater in sorted(raters)],
            )
            self._append_event(connection, "managed-copy-created", record, self._now())
        return {**record, "filename": filename}

    def erase_managed_copy(self, operator_token: str, copy_id: str) -> dict[str, Any]:
        """Commit operator-requested erasure, including an already absent managed file."""
        self._require_operator(operator_token)
        self._copy_name(copy_id, "export")
        with self._operations_transaction() as connection:
            row = connection.execute(
                "SELECT state FROM managed_copies WHERE copy_id=?", (copy_id,)
            ).fetchone()
            if row is None:
                raise PermissionError("managed copy is not registered")
            if row["state"] != "erased":
                connection.execute(
                    "UPDATE managed_copies SET state='erase_pending' WHERE copy_id=?", (copy_id,)
                )
                self._append_event(
                    connection, "managed-erasure-requested", {"copy_id": copy_id}, self._now()
                )
        self._reconcile_copies()
        return self.managed_copy_status(operator_token)

    def managed_copy_status(self, operator_token: str) -> dict[str, Any]:
        self._require_operator(operator_token)
        with self._transaction() as connection:
            copies = [
                {**record, "filename": self._copy_name(copy_id, str(record["kind"]))}
                for copy_id, record in self._records(connection).items()
            ]
            return {
                "operations_profile": OPERATIONS_PROFILE,
                "copies": copies,
                "managed_erasure_complete": all(
                    record["state"] != "erase_pending" for record in copies
                ),
                "external_copies_erased": False,
                "collection_authorized": False,
                "production_qualified": False,
            }

    def withdraw(self, withdrawal_token: str) -> dict[str, Any]:
        receipt = super().withdraw(withdrawal_token)
        return {
            **receipt,
            "managed_copy_erasure_complete": True,
            "managed_copy_scope": "registered local files; physical remnants unverified",
        }


__all__ = ["OPERATIONS_PROFILE", "HumanCollectionOperationsV2"]
