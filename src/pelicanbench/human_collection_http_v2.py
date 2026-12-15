"""Closed-by-default, synthetic loopback HTTP interface for the V2 study service.

This ASGI adapter adds no runtime dependency or production collection authority.
Its optional launcher uses the existing separately locked practice runtime. It
cannot be configured for a public origin, proxy trust, operator routes or cookies.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import math
import os
import re
import sqlite3
import stat
import threading
import time
import uuid
from collections import deque
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, cast
from urllib.parse import urlsplit

from .human_collection_v2 import HumanCollectionV2

type Receive = Callable[[], Awaitable[dict[str, Any]]]
type Send = Callable[[dict[str, Any]], Awaitable[None]]

_IDENTIFIER = re.compile(r"[A-Za-z0-9._-]{1,100}")
_AUTHORIZATION = re.compile(r"Bearer ([A-Za-z0-9_-]{32,128})")
_ASSETS = {
    "/": ("index.html", b"text/html; charset=utf-8"),
    "/app.js": ("app.js", b"text/javascript; charset=utf-8"),
    "/style.css": ("style.css", b"text/css; charset=utf-8"),
}
_SECURITY_HEADERS = (
    (b"cache-control", b"no-store"),
    (b"pragma", b"no-cache"),
    (b"referrer-policy", b"no-referrer"),
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"cross-origin-resource-policy", b"same-origin"),
    (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
    (
        b"content-security-policy",
        b"default-src 'none'; script-src 'self'; style-src 'self'; "
        b"img-src 'self' blob:; connect-src 'self'; base-uri 'none'; "
        b"form-action 'none'; frame-ancestors 'none'; object-src 'none'",
    ),
)


@dataclass(frozen=True, slots=True)
class CollectionHTTPPolicy:
    """An explicit, bounded synthetic exercise; public deployment is unsupported."""

    origin: str
    enabled: bool = False
    maximum_body_bytes: int = 32_768
    requests_per_minute: int = 240
    concurrent_requests: int = 4
    consent_delivery_capacity: int = 128
    body_timeout_seconds: float = 5.0

    def __post_init__(self) -> None:
        parsed = urlsplit(self.origin)
        try:
            port = parsed.port
        except ValueError as error:
            raise ValueError("synthetic origin requires an explicit loopback port") from error
        if (
            parsed.scheme != "http"
            or parsed.hostname != "127.0.0.1"
            or port is None
            or not 1024 <= port <= 65535
            or self.origin != f"http://127.0.0.1:{port}"
        ):
            raise ValueError("only an exact http://127.0.0.1:PORT synthetic origin is supported")
        if type(self.enabled) is not bool:
            raise ValueError("enabled must be an explicit boolean")
        for name, upper in (
            ("maximum_body_bytes", 32_768),
            ("requests_per_minute", 600),
            ("concurrent_requests", 8),
            ("consent_delivery_capacity", 128),
        ):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= upper:
                raise ValueError(f"{name} exceeds its supported bound")
        if (
            type(self.body_timeout_seconds) not in {int, float}
            or not math.isfinite(self.body_timeout_seconds)
            or not 0 < self.body_timeout_seconds <= 10
        ):
            raise ValueError("body timeout must be within ten seconds")


class _RequestFailure(Exception):
    def __init__(self, status: int, code: str) -> None:
        super().__init__(code)
        self.status = status
        self.code = code


@dataclass(frozen=True, slots=True)
class _ConsentDelivery:
    request_hash: str
    expires_at: float
    grant: dict[str, Any] = field(repr=False)


def _asset_bytes(root: Path, filename: str) -> bytes:
    """Load only explicit, bounded regular assets once; never serve arbitrary paths."""
    if root.absolute() != root.resolve():
        raise ValueError("the UI asset directory cannot contain symlinks")
    descriptor = os.open(root / filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= 262_144:
            raise ValueError("UI assets must be bounded nonempty regular files")
        payload = stream.read(262_145)
        after = os.fstat(stream.fileno())
        if (
            len(payload) != before.st_size
            or after.st_size != before.st_size
            or after.st_mtime_ns != before.st_mtime_ns
        ):
            raise ValueError("UI asset changed while it was being read")
    payload.decode("utf-8", errors="strict")
    return payload


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON member")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError("non-finite JSON number")


def _json_object(payload: bytes) -> dict[str, Any]:
    value: Any = json.loads(
        payload.decode("utf-8", errors="strict"),
        object_pairs_hook=_unique_object,
        parse_constant=_reject_constant,
    )
    if type(value) is not dict:
        raise ValueError("JSON body must be an object")
    pending: list[tuple[Any, int]] = [(value, 0)]
    count = 0
    while pending:
        item, depth = pending.pop()
        count += 1
        if count > 4096 or depth > 16:
            raise ValueError("JSON structure exceeds its bound")
        if isinstance(item, dict):
            mapping = cast("dict[str, Any]", item)
            pending.extend((child, depth + 1) for child in mapping.values())
            pending.extend((key, depth + 1) for key in mapping)
        elif isinstance(item, list):
            pending.extend((child, depth + 1) for child in cast("list[Any]", item))
        elif isinstance(item, str):
            item.encode("utf-8", errors="strict")
        elif isinstance(item, float) and not math.isfinite(item):
            raise ValueError("JSON numbers must be finite")
    return cast("dict[str, Any]", value)


def _fields(body: bytes, expected: set[str]) -> dict[str, Any]:
    value = _json_object(body)
    if set(value) != expected:
        raise ValueError("unexpected JSON members")
    return value


class HumanCollectionHTTPV2:
    """Serve synthetic consent, owned assignments and withdrawal over bounded ASGI.

    Bearer capabilities exist only in explicit Authorization headers and response
    bodies. The adapter has no operator HTTP surface, cookie authentication,
    request logging, analytics or remote-store configuration. The supplied service
    remains the authority for consent, ownership, stage ordering and erasure.
    """

    def __init__(
        self,
        service: HumanCollectionV2,
        *,
        assets: str | Path,
        policy: CollectionHTTPPolicy,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self.policy = policy
        self._service = service
        self._assets = {
            route: (_asset_bytes(Path(assets), filename), content_type)
            for route, (filename, content_type) in _ASSETS.items()
        }
        self._semaphore = asyncio.Semaphore(policy.concurrent_requests)
        self._requests: deque[float] = deque()
        self._monotonic = monotonic
        self._last_clock = float("-inf")
        self._deliveries: dict[str, _ConsentDelivery] = {}
        self._delivery_lock = threading.Lock()
        self._delivery_clock = float("-inf")

    def _accept_consent(self, token: str, body: bytes) -> dict[str, Any]:
        """Redeliver one original grant to an exact nonce-bound retry for sixty seconds."""
        fields = _fields(body, {"version", "document_hash", "accepted", "request_nonce"})
        nonce = fields["request_nonce"]
        if not isinstance(nonce, str):
            raise ValueError("a separate random consent request nonce is required")
        parsed = uuid.UUID(nonce)
        if parsed.version != 4 or str(parsed) != nonce:
            raise ValueError("consent request nonce must be a canonical random UUID")
        identity = hashlib.sha256(token.encode()).hexdigest()
        request_hash = hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()
        with self._delivery_lock:
            now = self._monotonic()
            if not math.isfinite(now) or now < self._delivery_clock:
                raise _RequestFailure(503, "clock-unavailable")
            self._delivery_clock = now
            self._deliveries = {
                key: value for key, value in self._deliveries.items() if now < value.expires_at
            }
            existing = self._deliveries.get(identity)
            if existing is not None:
                if not hmac.compare_digest(existing.request_hash, request_hash):
                    raise PermissionError("consent delivery request does not match")
                try:
                    # This is normal authorized core activity: idle last_seen may
                    # advance, but no expired session is revived. Cache and grant
                    # absolute deadlines never extend on a retry.
                    self._service.assignments(existing.grant["session_token"])
                except PermissionError:
                    del self._deliveries[identity]
                    raise
                return dict(existing.grant)
            if len(self._deliveries) >= self.policy.consent_delivery_capacity:
                # Do not consume an invitation without a reserved delivery slot,
                # or evict an unexpired record that another client may need.
                raise _RequestFailure(503, "consent-delivery-capacity")
            del fields["request_nonce"]
            grant = asdict(self._service.accept_consent(token, **fields))
            self._deliveries[identity] = _ConsentDelivery(request_hash, now + 60, grant)
            return dict(grant)

    def _rate_check(self) -> None:
        now = self._monotonic()
        if not math.isfinite(now) or now < self._last_clock:
            raise _RequestFailure(503, "clock-unavailable")
        self._last_clock = now
        while self._requests and self._requests[0] <= now - 60:
            self._requests.popleft()
        if len(self._requests) >= self.policy.requests_per_minute:
            raise _RequestFailure(429, "rate-limited")
        self._requests.append(now)

    def _headers(self, scope: Mapping[str, Any]) -> dict[bytes, bytes]:
        raw: list[tuple[bytes, bytes]] = scope.get("headers", [])
        if len(raw) > 32 or sum(len(key) + len(value) for key, value in raw) > 8192:
            raise _RequestFailure(400, "invalid-headers")
        headers: dict[bytes, bytes] = {}
        for name, value in raw:
            key = name.lower()
            if (
                key in headers
                or not re.fullmatch(rb"[a-z0-9-]+", key)
                or any(byte < 32 or byte == 127 for byte in value)
            ):
                raise _RequestFailure(400, "invalid-headers")
            headers[key] = value
        if headers.get(b"host") != self.policy.origin.removeprefix("http://").encode():
            raise _RequestFailure(403, "forbidden-origin")
        origin = headers.get(b"origin")
        if origin is not None and origin != self.policy.origin.encode():
            raise _RequestFailure(403, "forbidden-origin")
        if headers.get(b"sec-fetch-site", b"none") not in {b"none", b"same-origin"}:
            raise _RequestFailure(403, "forbidden-origin")
        if any(
            key in {b"cookie", b"forwarded", b"transfer-encoding", b"content-encoding", b"expect"}
            or key.startswith(b"x-forwarded-")
            for key in headers
        ):
            raise _RequestFailure(400, "unsupported-headers")
        client = scope.get("client")
        if not client or client[0] != "127.0.0.1" or scope.get("scheme") != "http":
            raise _RequestFailure(403, "loopback-required")
        path = scope.get("path", "")
        if (
            not isinstance(path, str)
            or not path.isascii()
            or len(path) > 512
            or scope.get("raw_path") != path.encode("ascii")
            or scope.get("query_string")
            or scope.get("root_path")
        ):
            raise _RequestFailure(400, "invalid-target")
        return headers

    async def _body(
        self, scope: Mapping[str, Any], headers: Mapping[bytes, bytes], receive: Receive
    ) -> bytes:
        method = scope["method"]
        length = headers.get(b"content-length", b"0")
        if not re.fullmatch(rb"0|[1-9][0-9]{0,5}", length):
            raise _RequestFailure(400, "invalid-length")
        expected = int(length)
        if expected > self.policy.maximum_body_bytes:
            raise _RequestFailure(413, "body-too-large")
        if method == "POST":
            if (
                b"content-length" not in headers
                or headers.get(b"content-type") != b"application/json"
            ):
                raise _RequestFailure(400, "json-body-required")
        elif expected != 0:
            raise _RequestFailure(400, "unexpected-body")
        parts: list[bytes] = []
        total = 0
        async with asyncio.timeout(self.policy.body_timeout_seconds):
            for _ in range(32):
                event = await receive()
                if event.get("type") != "http.request":
                    raise _RequestFailure(400, "incomplete-body")
                chunk = event.get("body", b"")
                if type(chunk) is not bytes:
                    raise _RequestFailure(400, "invalid-body")
                total += len(chunk)
                if total > self.policy.maximum_body_bytes:
                    raise _RequestFailure(413, "body-too-large")
                if total > expected:
                    raise _RequestFailure(400, "invalid-length")
                parts.append(chunk)
                if not event.get("more_body", False):
                    if total != expected:
                        raise _RequestFailure(400, "invalid-length")
                    return b"".join(parts)
        raise _RequestFailure(400, "body-fragment-limit")

    @staticmethod
    def _token(headers: Mapping[bytes, bytes]) -> str:
        match = _AUTHORIZATION.fullmatch(headers.get(b"authorization", b"").decode("ascii"))
        if match is None:
            raise _RequestFailure(401, "capability-required")
        return match[1]

    def _route(
        self, method: str, path: str, headers: Mapping[bytes, bytes], body: bytes
    ) -> tuple[bytes, bytes]:
        if method not in {"GET", "POST"}:
            raise _RequestFailure(405, "method-not-allowed")
        if path in self._assets:
            if method != "GET":
                raise _RequestFailure(405, "method-not-allowed")
            return self._assets[path]
        parts = path.strip("/").split("/")
        value: Any
        if path == "/api/consent":
            token = self._token(headers)
            if method == "GET":
                value = self._service.consent_document(token)
            else:
                value = self._accept_consent(token, body)
        elif path == "/api/withdraw":
            if method != "POST":
                raise _RequestFailure(405, "method-not-allowed")
            _fields(body, set())
            value = self._service.withdraw(self._token(headers))
        elif path == "/api/assignments":
            if method != "GET":
                raise _RequestFailure(405, "method-not-allowed")
            value = {"assignment_ids": self._service.assignments(self._token(headers))}
        elif (
            len(parts) in {3, 4, 5}
            and parts[:2] == ["api", "assignments"]
            and _IDENTIFIER.fullmatch(parts[2])
            and path == "/" + "/".join(parts)
        ):
            identifier = parts[2]
            if len(parts) == 3 and method == "GET":
                value = self._service.view(self._token(headers), identifier)
            elif len(parts) == 4 and parts[3] == "responses" and method == "POST":
                fields = _fields(body, {"stage", "response"})
                if not isinstance(fields["stage"], str) or type(fields["response"]) is not dict:
                    raise ValueError("response requires a stage and object")
                value = self._service.submit(self._token(headers), identifier, **fields)
            elif (
                len(parts) == 5
                and parts[3] == "media"
                and _IDENTIFIER.fullmatch(parts[4])
                and method == "GET"
            ):
                return self._service.media(self._token(headers), identifier, parts[4]), b"image/png"
            else:
                raise _RequestFailure(405, "method-not-allowed")
        else:
            raise _RequestFailure(404, "not-found")
        return json.dumps(
            value, allow_nan=False, ensure_ascii=False, separators=(",", ":")
        ).encode(), b"application/json"

    def _finish_cancelled_operation(self, operation: asyncio.Future[tuple[bytes, bytes]]) -> None:
        """The executor completion, not a repeatedly cancelled caller, owns this slot."""
        try:
            operation.exception()
        except asyncio.CancelledError:
            pass
        finally:
            self._semaphore.release()

    async def __call__(self, scope: Mapping[str, Any], receive: Receive, send: Send) -> None:
        """Handle one request; neither request bodies nor capabilities are logged."""
        if scope.get("type") != "http":
            raise ValueError("only HTTP scopes are supported; disable ASGI lifespan and WebSockets")
        acquired = False
        try:
            status, content_type = 200, b"application/json"
            try:
                if not self.policy.enabled:
                    raise _RequestFailure(503, "synthetic-interface-disabled")
                headers = self._headers(scope)
                self._rate_check()
                if self._semaphore.locked():
                    raise _RequestFailure(503, "request-capacity")
                await self._semaphore.acquire()
                acquired = True
                body = await self._body(scope, headers, receive)
                operation = asyncio.get_running_loop().run_in_executor(
                    None, self._route, scope["method"], scope["path"], headers, body
                )
                try:
                    payload, content_type = await asyncio.shield(operation)
                except asyncio.CancelledError:
                    # An executor future remains shielded from caller cancellation.
                    # Transfer permit ownership before returning; a second cancel
                    # cannot release capacity while its thread is still running.
                    acquired = False
                    operation.add_done_callback(self._finish_cancelled_operation)
                    raise
            except _RequestFailure as error:
                status, payload = error.status, json.dumps({"error": error.code}).encode()
            except PermissionError:
                status, payload = 403, b'{"error":"capability-or-state-denied"}'
            except (ValueError, TypeError, KeyError, RecursionError):
                status, payload = 400, b'{"error":"invalid-request"}'
            except TimeoutError:
                status, payload = 408, b'{"error":"body-timeout"}'
            except (OSError, sqlite3.Error):
                status, payload = 503, b'{"error":"store-unavailable"}'
            response_headers = [
                *_SECURITY_HEADERS,
                (b"content-type", content_type),
                (b"content-length", str(len(payload)).encode()),
            ]
            if status == 429:
                response_headers.append((b"retry-after", b"60"))
            try:
                async with asyncio.timeout(5):
                    await send(
                        {
                            "type": "http.response.start",
                            "status": status,
                            "headers": response_headers,
                        }
                    )
                    await send({"type": "http.response.body", "body": payload})
            except (OSError, TimeoutError):
                return
        finally:
            if acquired:
                self._semaphore.release()
