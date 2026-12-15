"""Versioned local study-service components, qualified with synthetic data only.

This is an authenticated storage/service boundary, not a participant-facing deployment
or an identity provider. It does not change the governed protocol or practice interface.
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
from collections.abc import Callable, Generator, Iterable, Mapping
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, field
from itertools import islice
from pathlib import Path
from typing import Any, Self, cast

from .human_study import STAGE_ORDER, CalibrationSession, validate_calibration_response
from .human_study_exchange import validate_human_calibration_returns
from .io import canonical_json, content_hash

SCHEMA_VERSION = "pelicanbench.human-collection-service.v2"
MAX_ASSIGNMENTS = 2_000
MAX_RESPONSE_BYTES = 16_384
MAX_PARTICIPANTS = 512
_TOKEN = re.compile(r"[A-Za-z0-9_-]{32,128}\Z")
_STATE_QUERIES = (
    "SELECT * FROM configuration ORDER BY rowid",
    "SELECT * FROM participants ORDER BY rowid",
    "SELECT * FROM allocations ORDER BY rowid",
    "SELECT * FROM invitations ORDER BY rowid",
    "SELECT * FROM consents ORDER BY rowid",
    "SELECT * FROM sessions ORDER BY rowid",
    "SELECT * FROM withdrawal_capabilities ORDER BY rowid",
    "SELECT * FROM withdrawal_receipts ORDER BY rowid",
    "SELECT * FROM revoked_subjects ORDER BY rowid",
    "SELECT * FROM responses ORDER BY rowid",
    "SELECT * FROM events ORDER BY rowid",
    "SELECT * FROM sqlite_sequence ORDER BY rowid",
)
_SCHEMA = """
CREATE TABLE configuration (payload TEXT NOT NULL, authentication TEXT NOT NULL);
CREATE TABLE state_authenticator (
  singleton INTEGER PRIMARY KEY CHECK(singleton=1), state_hmac TEXT NOT NULL
);
CREATE TABLE participants (rater_hash TEXT PRIMARY KEY);
CREATE TABLE allocations (
  assignment_id TEXT PRIMARY KEY,
  rater_hash TEXT NOT NULL REFERENCES participants ON DELETE CASCADE
);
CREATE TABLE invitations (
  token_hash TEXT PRIMARY KEY,
  rater_hash TEXT UNIQUE NOT NULL REFERENCES participants ON DELETE CASCADE,
  created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL
);
CREATE TABLE consents (
  rater_hash TEXT PRIMARY KEY REFERENCES participants ON DELETE CASCADE,
  version TEXT NOT NULL, document_hash TEXT NOT NULL, accepted_at INTEGER NOT NULL,
  withdrawal_deadline INTEGER NOT NULL
);
CREATE TABLE sessions (
  token_hash TEXT PRIMARY KEY,
  rater_hash TEXT UNIQUE NOT NULL REFERENCES participants ON DELETE CASCADE,
  created_at INTEGER NOT NULL, last_seen INTEGER NOT NULL, expires_at INTEGER NOT NULL
);
CREATE TABLE withdrawal_capabilities (
  token_hash TEXT PRIMARY KEY,
  rater_hash TEXT UNIQUE NOT NULL REFERENCES participants ON DELETE CASCADE,
  created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL
);
CREATE TABLE withdrawal_receipts (
  token_hash TEXT PRIMARY KEY, expires_at INTEGER NOT NULL, receipt TEXT NOT NULL
);
CREATE TABLE revoked_subjects (subject_tag TEXT PRIMARY KEY);
CREATE TABLE responses (
  sequence INTEGER PRIMARY KEY AUTOINCREMENT,
  event_sequence INTEGER NOT NULL UNIQUE REFERENCES events(sequence)
    DEFERRABLE INITIALLY DEFERRED,
  assignment_id TEXT NOT NULL, stage TEXT NOT NULL,
  rater_hash TEXT NOT NULL REFERENCES participants ON DELETE CASCADE,
  record TEXT NOT NULL, UNIQUE(assignment_id, stage)
);
CREATE TABLE events (
  sequence INTEGER PRIMARY KEY, kind TEXT NOT NULL, at INTEGER NOT NULL,
  payload_commitment TEXT NOT NULL, previous_hash TEXT, event_hash TEXT NOT NULL
);
CREATE TRIGGER responses_no_update BEFORE UPDATE ON responses
BEGIN SELECT RAISE(ABORT, 'responses are immutable'); END;
CREATE TRIGGER responses_withdrawal_only BEFORE DELETE ON responses
WHEN pb_withdrawal_authorized() <> 1
BEGIN SELECT RAISE(ABORT, 'responses require authenticated withdrawal'); END;
CREATE TRIGGER events_no_update BEFORE UPDATE ON events
BEGIN SELECT RAISE(ABORT, 'events are append only'); END;
CREATE TRIGGER events_no_delete BEFORE DELETE ON events
BEGIN SELECT RAISE(ABORT, 'events are append only'); END;
"""


@dataclass(frozen=True, slots=True)
class ConsentDocument:
    """Explicit local consent text and bounded capability/withdrawal lifetimes."""

    version: str
    text: str
    session_seconds: int = 3_600
    idle_seconds: int = 900
    invitation_seconds: int = 3_600
    withdrawal_seconds: int = 604_800

    def __post_init__(self) -> None:
        if type(self.version) is not str or not re.fullmatch(
            r"[A-Za-z0-9._-]{1,100}", self.version
        ):
            raise ValueError("consent version must be a bounded plain identifier")
        if type(self.text) is not str or not self.text.strip() or len(self.text.encode()) > 32_768:
            raise ValueError("consent document must contain 1-32,768 UTF-8 bytes")
        for name, upper in (
            ("session_seconds", 86_400),
            ("idle_seconds", 86_400),
            ("invitation_seconds", 86_400),
            ("withdrawal_seconds", 7_776_000),
        ):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= upper:
                raise ValueError(f"{name} exceeds its supported lifetime")
        if self.idle_seconds > self.session_seconds:
            raise ValueError("idle lifetime cannot exceed the absolute session lifetime")

    @property
    def sha256(self) -> str:
        return content_hash(self.text.encode())


@dataclass(frozen=True, slots=True)
class SessionGrant:
    """Secrets returned once to the authenticated invitation holder; never logged."""

    session_token: str = field(repr=False)
    withdrawal_token: str = field(repr=False)
    expires_at: int
    withdrawal_deadline: int


def _read_file(root: Path, relative: object, maximum: int) -> bytes:
    if not isinstance(relative, str):
        raise ValueError("study bundle requires relative string paths")
    path = root / relative
    if (
        Path(relative).is_absolute()
        or ".." in Path(relative).parts
        or "\\" in relative
        or path.resolve() != path.absolute()
        or not path.is_file()
        or not 0 < path.stat().st_size <= maximum
    ):
        raise ValueError("study bundle contains an unsafe or oversized file")
    with path.open("rb") as stream:
        payload = stream.read(maximum + 1)
    if len(payload) > maximum:
        raise ValueError("study bundle file exceeds its bound")
    return payload


def _response_snapshot(value: object) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError("response violates the existing calibration schema")
    mapping = cast("Mapping[str, Any]", value)
    if len(mapping) > 7:
        raise ValueError("response violates the existing calibration schema")
    return dict(mapping)


def _load_bundle(root: Path, expected_hash: str) -> tuple[dict[str, Any], dict[str, str]]:
    manifest_bytes = _read_file(root, "manifest.json", 2_000_000)
    if content_hash(manifest_bytes) != expected_hash:
        raise ValueError("study bundle does not match the independently retained manifest")
    manifest = json.loads(manifest_bytes)
    inventory: dict[str, str] = {}
    for entry in manifest["files"]:
        relative = entry["path"]
        if relative in inventory or relative == "manifest.json":
            raise ValueError("study bundle has duplicate files")
        payload = _read_file(root, relative, 20 * 1024 * 1024)
        if len(payload) != entry["byte_length"] or content_hash(payload) != entry["sha256"]:
            raise ValueError("study bundle file identity changed")
        inventory[relative] = entry["sha256"]
    actual = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() or path.is_symlink()
    }
    if actual != set(inventory) | {"manifest.json"}:
        raise ValueError("study bundle contains missing or unexpected files")
    plan = json.loads(_read_file(root, "restricted/study-plan.json", 20 * 1024 * 1024))
    assignments = plan["assignments"]
    if not 1 <= len(assignments) <= MAX_ASSIGNMENTS:
        raise ValueError("service supports 1-2,000 prepared assignments per store")
    identifiers = {item["assignment_id"] for item in assignments}
    if len(identifiers) != len(assignments):
        raise ValueError("study bundle assignments are not unique")
    for item in assignments:
        stages = item["stages"]
        if not stages or stages != [stage for stage in STAGE_ORDER if stage in stages]:
            raise ValueError("study bundle has an invalid stage order")
        if not set(item["prerequisites"]) <= identifiers:
            raise ValueError("study bundle has unknown prerequisites")
    return cast("dict[str, Any]", plan), inventory


class HumanCollectionV2:
    """Transactional local consent, assignment, response and withdrawal service.

    The process and private filesystem owner are trusted. All caller-facing operations
    require a scoped capability. External identity delivery, TLS, browser/CSRF handling,
    backup erasure and production authorization remain separate deployment obligations.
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
        _create: bool = False,
    ) -> None:
        if os.name != "posix":
            raise PermissionError("this private-store implementation requires POSIX permissions")
        if any(
            type(key) is not bytes or not 32 <= len(key) <= 128
            for key in (server_key, pseudonym_key)
        ):
            raise ValueError("separate server and pseudonym keys require 32-128 bytes")
        if hmac.compare_digest(server_key, pseudonym_key) or not _TOKEN.fullmatch(operator_token):
            raise ValueError("use distinct keys and a strong opaque operator capability")
        self.directory = Path(directory).absolute()
        self.database = self.directory / "responses.sqlite3"
        self._bundle = Path(bundle_directory).absolute()
        self._manifest_hash = expected_manifest_hash
        self._consent = consent
        self._server_key = server_key
        self._pseudonym_key = pseudonym_key
        self._clock = clock
        self._operator_hash = self._mac("operator", operator_token)
        self._plan, self._inventory = _load_bundle(self._bundle, expected_manifest_hash)
        if self._plan["consent_version"] != consent.version:
            raise ValueError("consent version must match the bound preparation bundle")
        self._assignments: dict[str, dict[str, Any]] = {
            item["assignment_id"]: item for item in self._plan["assignments"]
        }
        self._configuration = {
            "schema_version": SCHEMA_VERSION,
            "storage_revision": 3,
            "manifest_hash": expected_manifest_hash,
            "consent": asdict(consent),
            "operator_hash": self._operator_hash,
            "pseudonym_key_commitment": self._mac("pseudonym-key", pseudonym_key.hex()),
            "collection_authorized": False,
        }
        if _create:
            if self.directory.resolve() != self.directory:
                raise PermissionError("private store paths cannot contain symlinks")
            self.directory.mkdir(mode=0o700)
            descriptor = os.open(
                self.database, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600
            )
            os.close(descriptor)
            with closing(self._connect()) as connection:
                connection.executescript("BEGIN IMMEDIATE;\n" + _SCHEMA)
                payload = canonical_json(
                    {
                        "configuration": self._configuration,
                        "schema_hash": self._schema_hash(connection),
                    }
                )
                connection.execute(
                    "INSERT INTO configuration VALUES (?, ?)",
                    (payload, self._mac("configuration", payload)),
                )
                connection.execute(
                    "INSERT INTO state_authenticator VALUES (1, ?)",
                    (self._state_hmac(connection),),
                )
                connection.execute("COMMIT")
        with self._transaction():
            pass

    @classmethod
    def create(
        cls,
        *,
        directory: str | Path,
        bundle_directory: str | Path,
        expected_manifest_hash: str,
        consent: ConsentDocument,
        server_key: bytes,
        pseudonym_key: bytes,
        operator_token: str,
        clock: Callable[[], float] = time.time,
    ) -> Self:
        """Create a new owner-only store; existing directories are never overwritten."""
        return cls(
            directory=directory,
            bundle_directory=bundle_directory,
            expected_manifest_hash=expected_manifest_hash,
            consent=consent,
            server_key=server_key,
            pseudonym_key=pseudonym_key,
            operator_token=operator_token,
            clock=clock,
            _create=True,
        )

    def _mac(self, domain: str, value: str) -> str:
        return hmac.new(
            self._server_key, (domain + "\0" + value).encode(), hashlib.sha256
        ).hexdigest()

    def _now(self) -> int:
        value = self._clock()
        if type(value) not in {int, float} or not 0 <= value <= 2**53:
            raise ValueError("service clock must be a finite nonnegative UTC epoch")
        return int(value)

    def _require_operator(self, token: object) -> None:
        if (
            not isinstance(token, str)
            or not _TOKEN.fullmatch(token)
            or not hmac.compare_digest(self._mac("operator", token), self._operator_hash)
        ):
            raise PermissionError("operator authorization required")

    def _capability(self, domain: str, token: object) -> str:
        if not isinstance(token, str) or not _TOKEN.fullmatch(token):
            raise PermissionError("invalid or expired capability")
        return self._mac(domain, token)

    def _connect(self, *, withdrawal: bool = False) -> sqlite3.Connection:
        for path in (self.directory, self.database):
            details = path.stat()
            if path.resolve() != path or details.st_uid != os.getuid() or details.st_mode & 0o077:
                raise PermissionError("study store must be owner-only without symlinks")
        if not stat.S_ISREG(self.database.stat().st_mode):
            raise PermissionError("study database must be a regular file")
        connection = sqlite3.connect(
            self.database.as_uri() + "?mode=rw", uri=True, timeout=5, isolation_level=None
        )
        try:
            connection.row_factory = sqlite3.Row
            connection.create_function("pb_withdrawal_authorized", 0, lambda: int(withdrawal))
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA synchronous=FULL")
            connection.execute("PRAGMA secure_delete=ON")
            connection.execute("PRAGMA journal_mode=DELETE")
            connection.execute("PRAGMA max_page_count=32768")
            connection.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_048_576)
        except BaseException:
            connection.close()
            raise
        return connection

    @staticmethod
    def _schema_hash(connection: sqlite3.Connection) -> str:
        return content_hash(
            [
                list(row)
                for row in connection.execute(
                    "SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name"
                )
            ]
        )

    def _state_hmac(self, connection: sqlite3.Connection) -> str:
        digest = hmac.new(self._server_key, b"study-store-state\0", hashlib.sha256)
        for query in _STATE_QUERIES:
            digest.update(query.encode() + b"\0")
            for row in connection.execute(query):
                encoded = canonical_json(list(row)).encode()
                digest.update(len(encoded).to_bytes(8, "big"))
                digest.update(encoded)
        return digest.hexdigest()

    @contextmanager
    def _transaction(self, *, withdrawal: bool = False) -> Generator[sqlite3.Connection]:
        connection = self._connect(withdrawal=withdrawal)
        try:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT payload,authentication FROM configuration").fetchone()
            if row is None or not hmac.compare_digest(
                row["authentication"], self._mac("configuration", row["payload"])
            ):
                raise PermissionError("store configuration or server key does not authenticate")
            payload = json.loads(row["payload"])
            if payload != {
                "configuration": self._configuration,
                "schema_hash": self._schema_hash(connection),
            }:
                raise PermissionError("store configuration, schema or key binding changed")
            observed = self._audit(connection, None)
            authenticators = connection.execute(
                "SELECT singleton,state_hmac FROM state_authenticator"
            ).fetchall()
            if (
                len(authenticators) != 1
                or authenticators[0]["singleton"] != 1
                or not hmac.compare_digest(
                    authenticators[0]["state_hmac"], observed["state_hmac_sha256"]
                )
            ):
                raise PermissionError("authenticated state no longer matches the private store")
            yield connection
            updated = self._audit(connection, None)
            if (
                connection.execute(
                    "UPDATE state_authenticator SET state_hmac=? WHERE singleton=1",
                    (updated["state_hmac_sha256"],),
                ).rowcount
                != 1
            ):
                raise PermissionError("authenticated state checkpoint is missing")
            connection.execute("COMMIT")
        except BaseException:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    def _append_event(
        self, connection: sqlite3.Connection, kind: str, payload: Any, now: int
    ) -> dict[str, Any]:
        last = connection.execute(
            "SELECT sequence,event_hash,at FROM events ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        if last is not None and now < last["at"]:
            raise PermissionError("service clock moved backwards")
        event = {
            "sequence": 1 if last is None else last["sequence"] + 1,
            "kind": kind,
            "at": now,
            "payload_commitment": self._mac("event-payload", canonical_json(payload)),
            "previous_hash": None if last is None else last["event_hash"],
        }
        event_hash = self._mac("event", canonical_json(event))
        connection.execute("INSERT INTO events VALUES (?,?,?,?,?,?)", (*event.values(), event_hash))
        return {"sequence": event["sequence"], "event_hash": event_hash}

    def _audit(
        self, connection: sqlite3.Connection, expected_anchor: Mapping[str, Any] | None
    ) -> dict[str, Any]:
        previous: str | None = None
        count = 0
        for row in connection.execute("SELECT * FROM events ORDER BY sequence"):
            count += 1
            event = {
                name: row[name]
                for name in ("sequence", "kind", "at", "payload_commitment", "previous_hash")
            }
            if (
                row["sequence"] != count
                or row["previous_hash"] != previous
                or not hmac.compare_digest(
                    row["event_hash"], self._mac("event", canonical_json(event))
                )
            ):
                raise PermissionError("append-only event chain is damaged")
            previous = row["event_hash"]
        for row in connection.execute(
            "SELECT responses.*,events.kind AS event_kind,"
            "events.payload_commitment AS event_commitment "
            "FROM responses LEFT JOIN events ON events.sequence=responses.event_sequence"
        ):
            if row["event_kind"] != "response-locked" or not hmac.compare_digest(
                row["event_commitment"], self._mac("event-payload", row["record"])
            ):
                raise PermissionError("retained response does not match its authenticated event")
            record = json.loads(row["record"])
            if any(record[name] != row[name] for name in ("assignment_id", "stage", "rater_hash")):
                raise PermissionError("retained response ownership differs from its event")
        result = {
            "schema_version": SCHEMA_VERSION,
            "events": count,
            "head_hash": previous,
            "state_hmac_sha256": self._state_hmac(connection),
        }
        if expected_anchor is not None and dict(expected_anchor) != result:
            raise PermissionError("store does not match the independently retained audit anchor")
        return result

    def audit(
        self, operator_token: str, *, expected_anchor: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        """Verify authenticated append-only events; external anchors detect rollback."""
        self._require_operator(operator_token)
        with self._transaction() as connection:
            return self._audit(connection, expected_anchor)

    def invite(
        self, operator_token: str, *, participant_reference: str, rater_slots: Iterable[str]
    ) -> str:
        """Reserve complete prepared slots for an opaque external identity reference."""
        self._require_operator(operator_token)
        try:
            reference = uuid.UUID(participant_reference)
        except (ValueError, AttributeError) as error:
            raise ValueError(
                "participant reference must be an opaque UUID, not contact data"
            ) from error
        if str(reference) != participant_reference or reference.version != 4:
            raise ValueError("participant reference must be a canonical random UUID")
        slots = list(islice(rater_slots, 65))
        if not slots or len(slots) > 64 or len(set(slots)) != len(slots):
            raise ValueError("allocate 1-64 distinct rater slots at enrollment")
        items = [item for item in self._assignments.values() if item["rater_slot"] in slots]
        if {item["rater_slot"] for item in items} != set(slots):
            raise PermissionError("unknown or unavailable assignment allocation")
        groups: dict[tuple[str, str], str] = {}
        for item in items:
            group = (item["panel"], item["source_task_id"])
            if groups.setdefault(group, item["rater_slot"]) != item["rater_slot"]:
                raise PermissionError("one rater cannot occupy multiple slots for one panel/task")
        rater = hmac.new(
            self._pseudonym_key,
            (self._plan["study_id"] + "\0" + participant_reference).encode(),
            hashlib.sha256,
        ).hexdigest()
        token = secrets.token_urlsafe(32)
        now = self._now()
        with self._transaction() as connection:
            if (
                connection.execute(
                    "SELECT 1 FROM revoked_subjects WHERE subject_tag=?",
                    (self._mac("revoked-subject", rater),),
                ).fetchone()
                or connection.execute(
                    "SELECT 1 FROM participants WHERE rater_hash=?", (rater,)
                ).fetchone()
            ):
                raise PermissionError("subject is already enrolled or has withdrawn")
            if (
                connection.execute("SELECT COUNT(*) FROM participants").fetchone()[0]
                >= MAX_PARTICIPANTS
            ):
                raise ValueError("participant capacity reached")
            for item in items:
                if connection.execute(
                    "SELECT 1 FROM allocations WHERE assignment_id=?", (item["assignment_id"],)
                ).fetchone():
                    raise PermissionError("assignment is already owned")
            connection.execute("INSERT INTO participants VALUES (?)", (rater,))
            connection.executemany(
                "INSERT INTO allocations VALUES (?,?)",
                [(item["assignment_id"], rater) for item in items],
            )
            connection.execute(
                "INSERT INTO invitations VALUES (?,?,?,?)",
                (
                    self._capability("invitation", token),
                    rater,
                    now,
                    now + self._consent.invitation_seconds,
                ),
            )
            self._append_event(
                connection,
                "invitation-created",
                {"rater": rater, "assignments": [item["assignment_id"] for item in items]},
                now,
            )
        return token

    def _invitation(self, connection: sqlite3.Connection, token: str, now: int) -> sqlite3.Row:
        row = connection.execute(
            "SELECT * FROM invitations WHERE token_hash=?", (self._capability("invitation", token),)
        ).fetchone()
        if row is None or not row["created_at"] <= now < row["expires_at"]:
            raise PermissionError("invalid or expired invitation")
        return row

    def consent_document(self, invitation_token: str) -> dict[str, Any]:
        """Expose only the versioned document before consent, never assignment media."""
        with self._transaction() as connection:
            self._invitation(connection, invitation_token, self._now())
            return {
                "version": self._consent.version,
                "text": self._consent.text,
                "sha256": self._consent.sha256,
                "withdrawal_seconds": self._consent.withdrawal_seconds,
            }

    def accept_consent(
        self, invitation_token: str, *, version: str, document_hash: str, accepted: bool
    ) -> SessionGrant:
        """Consume one invitation and atomically persist consent plus scoped credentials."""
        if (
            accepted is not True
            or version != self._consent.version
            or document_hash != self._consent.sha256
        ):
            raise ValueError("explicit acceptance of the exact consent document is required")
        now = self._now()
        session_token, withdrawal_token = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        expires = now + self._consent.session_seconds
        deadline = now + self._consent.withdrawal_seconds
        with self._transaction() as connection:
            invitation = self._invitation(connection, invitation_token, now)
            rater = invitation["rater_hash"]
            connection.execute(
                "INSERT INTO consents VALUES (?,?,?,?,?)",
                (rater, version, document_hash, now, deadline),
            )
            connection.execute(
                "INSERT INTO sessions VALUES (?,?,?,?,?)",
                (self._capability("session", session_token), rater, now, now, expires),
            )
            connection.execute(
                "INSERT INTO withdrawal_capabilities VALUES (?,?,?,?)",
                (self._capability("withdrawal", withdrawal_token), rater, now, deadline),
            )
            connection.execute(
                "DELETE FROM invitations WHERE token_hash=?", (invitation["token_hash"],)
            )
            self._append_event(
                connection,
                "consent-accepted",
                {
                    "rater": rater,
                    "version": version,
                    "document_hash": document_hash,
                    "withdrawal_deadline": deadline,
                },
                now,
            )
        return SessionGrant(session_token, withdrawal_token, expires, deadline)

    def _authenticate(self, connection: sqlite3.Connection, token: str, now: int) -> str:
        token_hash = self._capability("session", token)
        row = connection.execute(
            "SELECT sessions.*,consents.version,consents.document_hash "
            "FROM sessions JOIN consents USING(rater_hash) WHERE token_hash=?",
            (token_hash,),
        ).fetchone()
        if (
            row is None
            or not row["last_seen"] <= now < row["expires_at"]
            or now - row["last_seen"] >= self._consent.idle_seconds
            or row["version"] != self._consent.version
            or row["document_hash"] != self._consent.sha256
        ):
            raise PermissionError("invalid or expired consent session")
        connection.execute("UPDATE sessions SET last_seen=? WHERE token_hash=?", (now, token_hash))
        return cast("str", row["rater_hash"])

    def assignments(self, session_token: str) -> tuple[str, ...]:
        """List only opaque owned assignments; duplicate relationships stay restricted."""
        with self._transaction() as connection:
            rater = self._authenticate(connection, session_token, self._now())
            return tuple(
                row[0]
                for row in connection.execute(
                    "SELECT assignment_id FROM allocations WHERE rater_hash=? ORDER BY assignment_id",
                    (rater,),
                )
            )

    def _owned(
        self, connection: sqlite3.Connection, rater: str, identifier: object
    ) -> dict[str, Any]:
        if (
            not isinstance(identifier, str)
            or len(identifier) > 100
            or connection.execute(
                "SELECT 1 FROM allocations WHERE assignment_id=? AND rater_hash=?",
                (identifier, rater),
            ).fetchone()
            is None
        ):
            raise PermissionError("assignment is not owned by this session")
        return self._assignments[identifier]

    def _stage_session(
        self, connection: sqlite3.Connection, item: Mapping[str, Any]
    ) -> CalibrationSession:
        session = CalibrationSession(
            item["assignment_id"], item["artifact_id"], tuple(item["stages"])
        )
        for stored in connection.execute(
            "SELECT record FROM responses WHERE assignment_id=? ORDER BY sequence",
            (item["assignment_id"],),
        ):
            row = json.loads(stored["record"])
            if session.submit(row["stage"], row["response"]).as_dict() != row["receipt"]:
                raise PermissionError("stored response receipt no longer authenticates its bytes")
        return session

    def _ready(
        self, connection: sqlite3.Connection, rater: str, item: Mapping[str, Any], stage: str
    ) -> None:
        if stage != "blind-recognition":
            owned = {
                row[0]
                for row in connection.execute(
                    "SELECT assignment_id FROM allocations WHERE rater_hash=?", (rater,)
                )
            }
            for identifier in owned:
                other = self._assignments[identifier]
                if (
                    other["source_task_id"] == item["source_task_id"]
                    and "blind-recognition" in other["stages"]
                    and connection.execute(
                        "SELECT 1 FROM responses WHERE assignment_id=? AND stage='blind-recognition'",
                        (identifier,),
                    ).fetchone()
                    is None
                ):
                    raise PermissionError("assignment is not ready for prompt disclosure")
        for prerequisite in item["prerequisites"]:
            previous = self._stage_session(connection, self._owned(connection, rater, prerequisite))
            if (
                (stage not in previous.completed_stages)
                if item["repeat_of"]
                else previous.next_stage is not None
            ):
                raise PermissionError("assignment prerequisites are not ready")

    def _view(self, connection: sqlite3.Connection, rater: str, identifier: str) -> dict[str, Any]:
        item = self._owned(connection, rater, identifier)
        session = self._stage_session(connection, item)
        stage = session.next_stage
        if stage is not None:
            self._ready(connection, rater, item, stage)
        prompt = None
        if stage is not None and stage != "blind-recognition":
            artifacts = self._plan["artifact_manifest"]["artifacts"]
            prompt = next(
                entry["prompt"]
                for entry in artifacts
                if entry["artifact_id"] == item["source_artifact_ids"][0]
            )
        return {
            "schema_version": SCHEMA_VERSION,
            "assignment_id": identifier,
            "artifact_id": item["artifact_id"],
            "image_ids": list(item["image_ids"]),
            "next_stage": stage,
            "completed_stages": list(session.completed_stages),
            "criterion": item["criterion"],
            "prompt": prompt,
        }

    def view(self, session_token: str, assignment_id: str) -> dict[str, Any]:
        """Return stage-allowed information only after durable prior-stage commits."""
        with self._transaction() as connection:
            rater = self._authenticate(connection, session_token, self._now())
            return self._view(connection, rater, assignment_id)

    def media(self, session_token: str, assignment_id: str, image_id: str) -> bytes:
        """Read one owned, stage-available canonical image with its bound digest."""
        with self._transaction() as connection:
            rater = self._authenticate(connection, session_token, self._now())
            view = self._view(connection, rater, assignment_id)
            if image_id not in view["image_ids"]:
                raise PermissionError("image is not owned by this assignment")
            relative = f"blinded/media/{image_id}.png"
            payload = _read_file(self._bundle, relative, 20 * 1024 * 1024)
            if content_hash(payload) != self._inventory[relative]:
                raise ValueError("study bundle media changed")
            return payload

    def submit(
        self, session_token: str, assignment_id: str, stage: str, response: Mapping[str, Any]
    ) -> dict[str, Any]:
        """Atomically append a valid stage once; identical retries return its receipt."""
        response = _response_snapshot(response)
        if not validate_calibration_response(stage, response).valid:
            raise ValueError("response violates the existing calibration schema")
        body = canonical_json(dict(response))
        if len(body.encode()) > MAX_RESPONSE_BYTES:
            raise ValueError("response exceeds its byte bound")
        now = self._now()
        with self._transaction() as connection:
            rater = self._authenticate(connection, session_token, now)
            item = self._owned(connection, rater, assignment_id)
            existing = connection.execute(
                "SELECT record FROM responses WHERE assignment_id=? AND stage=?",
                (assignment_id, stage),
            ).fetchone()
            if existing is not None:
                row = json.loads(existing["record"])
                if canonical_json(row["response"]) != body:
                    raise ValueError("stage is already locked with different bytes")
                self._stage_session(connection, item)
                return cast("dict[str, Any]", row["receipt"])
            self._ready(connection, rater, item, stage)
            session = self._stage_session(connection, item)
            receipt = session.submit(stage, response).as_dict()
            row = {
                "assignment_id": assignment_id,
                "artifact_id": item["artifact_id"],
                "panel": item["panel"],
                "consent_version": self._consent.version,
                "rater_hash": rater,
                "stage": stage,
                "response": json.loads(body),
                "receipt": receipt,
            }
            event_sequence = connection.execute(
                "SELECT COALESCE(MAX(sequence),0)+1 FROM events"
            ).fetchone()[0]
            connection.execute(
                "INSERT INTO responses(event_sequence,assignment_id,stage,rater_hash,record) "
                "VALUES (?,?,?,?,?)",
                (event_sequence, assignment_id, stage, rater, canonical_json(row)),
            )
            event = self._append_event(connection, "response-locked", row, now)
            if event["sequence"] != event_sequence:
                raise PermissionError("response event sequence changed inside its transaction")
            return receipt

    def withdraw(self, withdrawal_token: str) -> dict[str, Any]:
        """Erase response/consent/session payloads within the separate withdrawal window.

        Minimal keyed commitments and a capability-bound retry receipt remain.
        This does not erase external exports, backups or physical storage snapshots.
        """
        now = self._now()
        token_hash = self._capability("withdrawal", withdrawal_token)
        with self._transaction(withdrawal=True) as connection:
            prior = connection.execute(
                "SELECT * FROM withdrawal_receipts WHERE token_hash=?", (token_hash,)
            ).fetchone()
            if prior is not None:
                receipt = json.loads(prior["receipt"])
                if not receipt["at"] <= now < prior["expires_at"]:
                    raise PermissionError("withdrawal capability expired")
                return cast("dict[str, Any]", receipt)
            authorization = connection.execute(
                "SELECT * FROM withdrawal_capabilities WHERE token_hash=?", (token_hash,)
            ).fetchone()
            if (
                authorization is None
                or not authorization["created_at"] <= now < authorization["expires_at"]
            ):
                raise PermissionError("invalid or expired withdrawal capability")
            rater = authorization["rater_hash"]
            count = connection.execute(
                "SELECT COUNT(*) FROM responses WHERE rater_hash=?", (rater,)
            ).fetchone()[0]
            connection.execute(
                "INSERT INTO revoked_subjects VALUES (?)", (self._mac("revoked-subject", rater),)
            )
            connection.execute("DELETE FROM participants WHERE rater_hash=?", (rater,))
            event = self._append_event(
                connection,
                "withdrawal-completed",
                {
                    "subject_commitment": self._mac("withdrawn-subject", rater),
                    "responses_erased": count,
                },
                now,
            )
            receipt = {
                "schema_version": SCHEMA_VERSION,
                "responses_erased": count,
                "at": now,
                "event": event,
                "external_copies_erased": False,
            }
            connection.execute(
                "INSERT INTO withdrawal_receipts VALUES (?,?,?)",
                (token_hash, authorization["expires_at"], canonical_json(receipt)),
            )
            return receipt

    def export(self, operator_token: str) -> dict[str, Any]:
        """Export only nonwithdrawn allowlisted rows after operator authorization."""
        self._require_operator(operator_token)
        with self._transaction() as connection:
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


__all__ = ["ConsentDocument", "HumanCollectionV2", "SessionGrant"]
