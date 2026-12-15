from __future__ import annotations

import asyncio
import json
import secrets
import threading
import uuid
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image

from pelicanbench.human_collection_http_v2 import CollectionHTTPPolicy, HumanCollectionHTTPV2
from pelicanbench.human_collection_v2 import ConsentDocument, HumanCollectionV2
from pelicanbench.human_study_exchange import prepare_human_calibration_study
from pelicanbench.io import content_hash, read_json

pytestmark = pytest.mark.integration
ROOT = Path(__file__).resolve().parents[2]
ORIGIN = "http://127.0.0.1:8765"
ASSETS = ROOT / "hf/human-calibration/collection-v2"
BLIND = {
    "animal_open_text": "synthetic bird",
    "mobile_object_open_text": "synthetic bicycle",
    "relation_open_text": "synthetic riding",
    "recognition_confidence": 80,
}


@pytest.fixture
def collection(tmp_path):
    media = tmp_path / "images"
    media.mkdir()
    candidates, artifacts = [], []
    for index in range(2):
        path = media / f"synthetic-{index}.png"
        Image.new("RGB", (8, 8), (50 + 70 * index, 90, 120)).save(path)
        candidates.append(
            {
                "artifact_id": path.stem,
                "task_id": "synthetic-task",
                "scenario_id": "synthetic-task",
                "model_id": f"synthetic-system-{index}",
                "interface_stratum": "svg",
                "animal_id": "pelican",
                "automatic_score": 0.2 + 0.5 * index,
                "judge_disagreement": 0.3,
                "valid": True,
            }
        )
        artifacts.append(
            {
                "artifact_id": path.stem,
                "task_id": "synthetic-task",
                "path": path.name,
                "sha256": content_hash(path.read_bytes()),
                "byte_length": path.stat().st_size,
                "media_type": "image/png",
                "prompt": "A private synthetic prompt.",
            }
        )
    protocol, governance = tmp_path / "protocol.md", tmp_path / "governance.json"
    protocol.write_text("Synthetic HTTP exercise only.\n")
    governance.write_text('{"synthetic_only":true,"collection_authorized":false}\n')
    bundle = tmp_path / "prepared"
    result = prepare_human_calibration_study(
        candidates,
        {
            "schema_version": "1.1.0",
            "seed": 17,
            "target_artifacts": 2,
            "duplicate_fraction": 0.0,
            "stage_order": ["blind-recognition", "prompt-aware-criteria", "pairwise-preference"],
            "panels": [
                {
                    "panel_id": "public",
                    "ratings_per_artifact": 2,
                    "stages": ["blind-recognition", "prompt-aware-criteria", "pairwise-preference"],
                    "eligible_animal_ids": [],
                    "eligible_interface_strata": [],
                }
            ],
        },
        {"schema_version": "1.0.0", "artifacts": artifacts},
        artifact_root=media,
        output_directory=bundle,
        study_id="synthetic-http-v2",
        consent_version="synthetic-consent-v2",
        blinding_key=secrets.token_bytes(32),
        protocol_path=protocol,
        governance_path=governance,
    )
    clock = [1_800_000_000.0]
    operator = secrets.token_urlsafe(32)
    service = HumanCollectionV2.create(
        directory=tmp_path / "store",
        bundle_directory=bundle,
        expected_manifest_hash=result["manifest_hash"],
        consent=ConsentDocument(
            "synthetic-consent-v2",
            "Synthetic consent. No real participants.",
            session_seconds=60,
            idle_seconds=10,
            withdrawal_seconds=100,
        ),
        server_key=secrets.token_bytes(32),
        pseudonym_key=secrets.token_bytes(32),
        operator_token=operator,
        clock=lambda: clock[0],
    )
    plan = read_json(bundle / "restricted/study-plan.json")
    slots = sorted({row["rater_slot"] for row in plan["assignments"]})
    invitations = [
        service.invite(operator, participant_reference=person, rater_slots=[slot])
        for person, slot in zip(
            ["74bf0e08-12e9-4c01-967f-c4d131a5eae1", "6b39f81b-e7ec-4e39-ae72-65e49806010c"],
            slots,
            strict=True,
        )
    ]
    app = HumanCollectionHTTPV2(
        service, assets=ASSETS, policy=CollectionHTTPPolicy(origin=ORIGIN, enabled=True)
    )
    return app, service, operator, invitations, clock


async def exchange(
    app,
    path,
    *,
    method="GET",
    token=None,
    value=None,
    raw=None,
    extra_headers=(),
    scope_changes=None,
    messages=None,
):
    body = json.dumps(value).encode() if value is not None else raw or b""
    headers = [(b"host", b"127.0.0.1:8765"), (b"origin", ORIGIN.encode())]
    if token:
        headers.append((b"authorization", f"Bearer {token}".encode()))
    if method == "POST":
        headers += [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode()),
        ]
    headers += list(extra_headers)
    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": headers,
        "scheme": "http",
        "client": ("127.0.0.1", 12345),
    }
    scope.update(scope_changes or {})
    pending = list(messages) if messages is not None else [{"type": "http.request", "body": body}]
    sent = []

    async def receive():
        await asyncio.sleep(0)
        return pending.pop(0) if pending else {"type": "http.disconnect"}

    async def send(message):
        await asyncio.sleep(0)
        sent.append(message)

    await app(scope, receive, send)
    return sent[0]["status"], dict(sent[0]["headers"]), sent[1]["body"]


def request(*args, **kwargs):
    status, headers, payload = asyncio.run(exchange(*args, **kwargs))
    value = json.loads(payload) if headers.get(b"content-type") == b"application/json" else payload
    return status, headers, value


def consent(app, invitation):
    status, _, document = request(app, "/api/consent", token=invitation)
    assert status == 200
    status, _, grant = request(
        app,
        "/api/consent",
        method="POST",
        token=invitation,
        value={
            "version": document["version"],
            "document_hash": document["sha256"],
            "accepted": True,
            "request_nonce": str(uuid.uuid4()),
        },
    )
    assert status == 200
    return grant


def test_closed_default_and_loopback_only(collection):
    _, service, _, _, _ = collection
    closed = HumanCollectionHTTPV2(
        service, assets=ASSETS, policy=CollectionHTTPPolicy(origin=ORIGIN)
    )
    assert request(closed, "/")[0] == 503
    for origin in [
        "https://example.test",
        "http://0.0.0.0:8765",
        "http://localhost:8765",
        "http://127.0.0.1:8765/path",
        "http://user@127.0.0.1:8765",
    ]:
        with pytest.raises(ValueError):
            CollectionHTTPPolicy(origin=origin, enabled=True)


def test_real_service_consent_isolation_stages_and_withdrawal(collection):
    app, service, operator, invitations, clock = collection
    assert request(app, "/api/assignments", token=invitations[0])[0] == 403
    grant_a, grant_b = (consent(app, token) for token in invitations)
    token = grant_a["session_token"]
    status, headers, assignments = request(app, "/api/assignments", token=token)
    assert status == 200 and headers[b"cache-control"] == b"no-store"
    identifiers = assignments["assignment_ids"]
    available = [
        (identifier, request(app, f"/api/assignments/{identifier}", token=token))
        for identifier in identifiers
    ]
    identifier, (status, _, before) = next(
        (identifier, result)
        for identifier, result in available
        if result[0] == 200 and result[2]["next_stage"] == "blind-recognition"
    )
    assert before["prompt"] is None
    assert request(app, f"/api/assignments/{identifier}", token=grant_b["session_token"])[0] == 403
    image = before["image_ids"][0]
    status, _, png = request(app, f"/api/assignments/{identifier}/media/{image}", token=token)
    assert status == 200 and png.startswith(b"\x89PNG")
    body = {"stage": "blind-recognition", "response": BLIND}
    first = request(
        app, f"/api/assignments/{identifier}/responses", method="POST", token=token, value=body
    )
    assert first[0] == 200
    assert (
        request(
            app, f"/api/assignments/{identifier}/responses", method="POST", token=token, value=body
        )
        == first
    )
    assert (
        request(
            app,
            f"/api/assignments/{identifier}/responses",
            method="POST",
            token=token,
            value={**body, "response": {**BLIND, "recognition_confidence": 20}},
        )[0]
        == 400
    )
    clock[0] += 61
    assert request(app, "/api/assignments", token=token)[0] == 403
    status, _, receipt = request(
        app, "/api/withdraw", method="POST", token=grant_a["withdrawal_token"], value={}
    )
    assert status == 200 and receipt["responses_erased"] == 1
    assert receipt["external_copies_erased"] is False
    assert (
        request(app, "/api/withdraw", method="POST", token=grant_a["withdrawal_token"], value={})[2]
        == receipt
    )
    assert service.export(operator)["rows"] == []
    assert request(app, "/api/assignments", token=token)[0] == 403


@pytest.mark.parametrize(
    "headers,change",
    [
        ([(b"origin", b"https://evil.test")], None),
        ([(b"host", b"evil.test")], None),
        ([(b"cookie", b"session=ambient")], None),
        ([(b"sec-fetch-site", b"cross-site")], None),
        ([(b"transfer-encoding", b"chunked")], None),
        ([(b"x-forwarded-for", b"127.0.0.1")], None),
        ([], {"query_string": b"token=secret"}),
        ([], {"client": ("203.0.113.1", 12345)}),
        ([], {"scheme": "https"}),
        ([], {"raw_path": b"/%61pi/consent"}),
    ],
)
def test_http_boundaries_fail_without_calling_service(collection, monkeypatch, headers, change):
    app, service, _, invitations, _ = collection
    monkeypatch.setattr(
        service, "consent_document", lambda *_: pytest.fail("boundary reached the service")
    )
    status, response_headers, _ = request(
        app, "/api/consent", token=invitations[0], extra_headers=headers, scope_changes=change
    )
    assert status in {400, 403}
    assert response_headers[b"cache-control"] == b"no-store"
    assert b"access-control-allow-origin" not in response_headers


@pytest.mark.parametrize(
    "body",
    [
        b'{"accepted":true,"accepted":false}',
        b'{"accepted":NaN}',
        b'{"accepted":Infinity}',
        b'{"x":"\\ud800"}',
        b"[]",
        b'{"extra":true}',
        b"\xff",
        b"{" + b" " * 33000 + b"}",
    ],
)
def test_malformed_json_cannot_consume_invitation(collection, body):
    app, _, _, invitations, _ = collection
    assert request(app, "/api/consent", method="POST", token=invitations[0], raw=body)[0] in {
        400,
        413,
    }
    assert request(app, "/api/consent", token=invitations[0])[0] == 200


def test_operator_routes_and_invalid_scope_methods_remain_closed(collection):
    app, _, operator, _, _ = collection
    for path in [
        "/api/invite",
        "/api/export",
        "/api/audit",
        "/docs",
        "/openapi.json",
        "/../private-store",
    ]:
        assert request(app, path, token=operator)[0] == 404
    assert request(app, "/api/withdraw", method="DELETE", token=operator)[0] == 405
    assert request(app, "/api/consent", token=operator, method="OPTIONS")[0] == 405


def test_assets_are_allowlisted_cached_in_memory_and_no_credentials_persist(collection):
    app, _, _, _, _ = collection
    for path in ["/", "/app.js", "/style.css"]:
        status, headers, payload = request(app, path)
        assert status == 200 and payload
        assert headers[b"x-frame-options"] == b"DENY"
        assert b"frame-ancestors 'none'" in headers[b"content-security-policy"]
    script = request(app, "/app.js")[2].decode()
    assert (
        "localStorage" not in script
        and "sessionStorage" not in script
        and "document.cookie" not in script
    )
    assert request(app, "/index.html")[0] == 404


def test_rate_limit_has_bounded_state_and_window_recovery(collection):
    _, service, _, invitations, _ = collection
    time = [0.0]
    app = HumanCollectionHTTPV2(
        service,
        assets=ASSETS,
        policy=CollectionHTTPPolicy(origin=ORIGIN, enabled=True, requests_per_minute=2),
        monotonic=lambda: time[0],
    )
    for _ in range(2):
        assert request(app, "/api/consent", token=invitations[0])[0] == 200
    assert request(app, "/api/consent", token=invitations[0])[0] == 429
    time[0] = 60
    assert request(app, "/api/consent", token=invitations[0])[0] == 200
    with pytest.raises(ValueError):
        replace(app.policy, requests_per_minute=0)


def test_body_length_mismatch_disconnect_and_nested_exhaustion_fail_closed(collection):
    app, _, _, invitations, _ = collection
    for messages in [
        [{"type": "http.disconnect"}],
        [{"type": "http.request", "body": b"x"}],
        [{"type": "http.request", "body": b"", "more_body": True}] * 33,
    ]:
        assert (
            request(
                app,
                "/api/consent",
                method="POST",
                token=invitations[0],
                value={},
                messages=messages,
            )[0]
            == 400
        )
    assert (
        request(
            app, "/api/consent", method="POST", token=invitations[0], raw=b"[" * 1200 + b"]" * 1200
        )[0]
        == 400
    )


def test_repeated_cancellation_cannot_release_a_running_service_thread(collection, monkeypatch):
    _, service, _, invitations, _ = collection
    app = HumanCollectionHTTPV2(
        service,
        assets=ASSETS,
        policy=CollectionHTTPPolicy(origin=ORIGIN, enabled=True, concurrent_requests=1),
    )
    entered, release = threading.Event(), threading.Event()
    active = [0, 0]

    def blocked(_token):
        active[0] += 1
        active[1] = max(active)
        entered.set()
        try:
            if not release.wait(5):
                raise AssertionError("test service was not released")
            return {"synthetic": True}
        finally:
            active[0] -= 1

    monkeypatch.setattr(service, "consent_document", blocked)

    async def exercise():
        first = asyncio.create_task(exchange(app, "/api/consent", token=invitations[0]))
        try:
            assert await asyncio.to_thread(entered.wait, 2)
            first.cancel()
            await asyncio.sleep(0)
            first.cancel()
            for _ in range(10):
                await asyncio.sleep(0)
            assert app._semaphore.locked()
            assert (await exchange(app, "/api/consent", token=invitations[0]))[0] == 503
            assert active[1] == 1
        finally:
            release.set()
            with pytest.raises(asyncio.CancelledError):
                await first
        for _ in range(100):
            if not app._semaphore.locked():
                break
            await asyncio.sleep(0.001)
        assert (await exchange(app, "/api/consent", token=invitations[0]))[0] == 200

    asyncio.run(exercise())


def test_lost_consent_delivery_retries_exact_nonce_once_and_revokes_with_core(collection):
    app, service, operator, invitations, clock = collection
    document = request(app, "/api/consent", token=invitations[0])[2]
    body = {
        "version": document["version"],
        "document_hash": document["sha256"],
        "accepted": True,
        "request_nonce": str(uuid.uuid4()),
    }

    async def lose_delivery():
        payload = json.dumps(body).encode()

        async def receive():
            await asyncio.sleep(0)
            return {"type": "http.request", "body": payload}

        async def send(_message):
            await asyncio.sleep(0)
            raise OSError("synthetic lost HTTP response")

        await app(
            {
                "type": "http",
                "method": "POST",
                "path": "/api/consent",
                "raw_path": b"/api/consent",
                "query_string": b"",
                "scheme": "http",
                "client": ("127.0.0.1", 12345),
                "headers": [
                    (b"host", b"127.0.0.1:8765"),
                    (b"origin", ORIGIN.encode()),
                    (b"authorization", f"Bearer {invitations[0]}".encode()),
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(payload)).encode()),
                ],
            },
            receive,
            send,
        )

    asyncio.run(lose_delivery())
    before = service.audit(operator)
    first = request(app, "/api/consent", method="POST", token=invitations[0], value=body)
    assert first[0] == 200
    assert request(app, "/api/consent", method="POST", token=invitations[0], value=body) == first
    assert service.audit(operator)["events"] == before["events"]
    assert request(app, "/api/consent", token=invitations[0])[0] == 403
    assert (
        request(
            app,
            "/api/consent",
            method="POST",
            token=invitations[0],
            value={key: value for key, value in body.items() if key != "request_nonce"},
        )[0]
        == 400
    )
    assert (
        request(
            app,
            "/api/consent",
            method="POST",
            token=invitations[0],
            value={**body, "request_nonce": str(uuid.uuid4())},
        )[0]
        == 403
    )
    assert (
        request(
            app,
            "/api/consent",
            method="POST",
            token=invitations[0],
            value={**body, "accepted": False},
        )[0]
        == 403
    )
    assert (
        request(app, "/api/withdraw", method="POST", token=first[2]["withdrawal_token"], value={})[
            0
        ]
        == 200
    )
    assert request(app, "/api/consent", method="POST", token=invitations[0], value=body)[0] == 403
    assert clock[0] == 1_800_000_000.0


def test_consent_delivery_capacity_precedes_consumption_and_ttl_never_extends(collection):
    _, service, _, invitations, _ = collection
    now = [0.0]
    app = HumanCollectionHTTPV2(
        service,
        assets=ASSETS,
        policy=CollectionHTTPPolicy(origin=ORIGIN, enabled=True, consent_delivery_capacity=1),
        monotonic=lambda: now[0],
    )
    documents = [request(app, "/api/consent", token=token)[2] for token in invitations]
    bodies = [
        {
            "version": doc["version"],
            "document_hash": doc["sha256"],
            "accepted": True,
            "request_nonce": str(uuid.uuid4()),
        }
        for doc in documents
    ]
    first = request(app, "/api/consent", method="POST", token=invitations[0], value=bodies[0])
    assert first[0] == 200
    assert (
        request(app, "/api/consent", method="POST", token=invitations[1], value=bodies[1])[0] == 503
    )
    assert request(app, "/api/consent", token=invitations[1])[0] == 200
    now[0] = 59
    assert (
        request(app, "/api/consent", method="POST", token=invitations[0], value=bodies[0]) == first
    )
    now[0] = 60
    assert (
        request(app, "/api/consent", method="POST", token=invitations[0], value=bodies[0])[0] == 403
    )
    assert (
        request(app, "/api/consent", method="POST", token=invitations[1], value=bodies[1])[0] == 200
    )


def test_consent_delivery_cannot_survive_session_expiry_or_adapter_restart(collection):
    app, service, _, invitations, clock = collection
    document = request(app, "/api/consent", token=invitations[0])[2]
    body = {
        "version": document["version"],
        "document_hash": document["sha256"],
        "accepted": True,
        "request_nonce": str(uuid.uuid4()),
    }
    assert request(app, "/api/consent", method="POST", token=invitations[0], value=body)[0] == 200
    restarted = HumanCollectionHTTPV2(service, assets=ASSETS, policy=app.policy)
    assert (
        request(restarted, "/api/consent", method="POST", token=invitations[0], value=body)[0]
        == 403
    )
    clock[0] += 61
    assert request(app, "/api/consent", method="POST", token=invitations[0], value=body)[0] == 403


def test_concurrent_consent_retry_has_one_durable_transition(collection):
    app, service, operator, invitations, _ = collection
    document = request(app, "/api/consent", token=invitations[0])[2]
    body = {
        "version": document["version"],
        "document_hash": document["sha256"],
        "accepted": True,
        "request_nonce": str(uuid.uuid4()),
    }
    before = service.audit(operator)["events"]

    async def concurrent():
        return await asyncio.gather(
            *[
                exchange(app, "/api/consent", method="POST", token=invitations[0], value=body)
                for _ in range(2)
            ]
        )

    first, second = asyncio.run(concurrent())
    assert first == second and first[0] == 200
    assert service.audit(operator)["events"] == before + 1


@pytest.mark.parametrize(
    "change",
    [
        {"enabled": "yes"},
        {"maximum_body_bytes": 32769},
        {"requests_per_minute": True},
        {"concurrent_requests": 9},
        {"consent_delivery_capacity": 129},
        {"body_timeout_seconds": 0},
        {"body_timeout_seconds": float("nan")},
        {"origin": "http://127.0.0.1:invalid"},
    ],
)
def test_policy_rejects_unsupported_configuration(change):
    with pytest.raises(ValueError):
        CollectionHTTPPolicy(**{"origin": ORIGIN, **change})


@pytest.mark.parametrize(
    "headers",
    [
        [(b"host", b"unrelated.invalid")],
        [(b"host", b"127.0.0.1:8765"), (b"origin", b"https://unrelated.invalid")],
        [(b"host", b"127.0.0.1:8765"), (b"authorization", b"Bearer \xff")],
        [(b"host", b"127.0.0.1:8765")] + [(f"x-{index}".encode(), b"x") for index in range(33)],
        [(b"host", b"127.0.0.1:8765"), (b"x-large", b"x" * 8193)],
        [(b"host", b"127.0.0.1:8765"), (b"x-bad", b"value\r\nInjected: yes")],
    ],
)
def test_realistic_header_violations_fail_closed(collection, headers):
    app, _, _, _, _ = collection
    assert request(app, "/api/consent", scope_changes={"headers": headers})[0] in {400, 403}


def test_capability_body_method_and_store_error_boundaries(collection, monkeypatch):
    app, service, _, invitations, _ = collection
    assert request(app, "/api/consent")[0] == 401
    assert request(app, "/", method="POST", value={})[0] == 405
    assert request(app, "/api/assignments", method="POST", token=invitations[0], value={})[0] == 405
    assert request(app, "/api/withdraw", token=invitations[0])[0] == 405
    assert (
        request(
            app, "/api/consent", token=invitations[0], extra_headers=[(b"content-length", b"1")]
        )[0]
        == 400
    )
    assert (
        request(
            app, "/api/consent", token=invitations[0], extra_headers=[(b"content-length", b"-1")]
        )[0]
        == 400
    )
    assert (
        request(
            app,
            "/api/consent",
            method="POST",
            token=invitations[0],
            value={},
            scope_changes={
                "headers": [(b"host", b"127.0.0.1:8765"), (b"content-type", b"text/plain")]
            },
        )[0]
        == 400
    )
    with monkeypatch.context() as patch:

        def unavailable(_token):
            raise OSError("private path and synthetic token must not reach the response")

        patch.setattr(service, "consent_document", unavailable)
        status, _, body = request(app, "/api/consent", token=invitations[0])
        assert status == 503 and body == {"error": "store-unavailable"}
    assert request(app, "/api/consent", token=invitations[0])[0] == 200


@pytest.mark.parametrize(
    "raw",
    [
        b'{"x":1e999}',
        b'{"x":' + b"[" * 18 + b"0" + b"]" * 18 + b"}",
        b'{"x":[' + b"0," * 4096 + b"0]}",
    ],
)
def test_json_resource_and_finite_number_limits(collection, raw):
    app, _, _, invitations, _ = collection
    assert request(app, "/api/consent", method="POST", token=invitations[0], raw=raw)[0] == 400


def test_slow_body_timeout_releases_capacity(collection):
    _, service, _, _, _ = collection
    app = HumanCollectionHTTPV2(
        service,
        assets=ASSETS,
        policy=CollectionHTTPPolicy(
            origin=ORIGIN, enabled=True, body_timeout_seconds=0.01, concurrent_requests=1
        ),
    )

    async def run():
        sent = []

        async def receive():
            await asyncio.Event().wait()

        async def send(message):
            await asyncio.sleep(0)
            sent.append(message)

        await app(
            {
                "type": "http",
                "method": "GET",
                "path": "/",
                "raw_path": b"/",
                "query_string": b"",
                "headers": [(b"host", b"127.0.0.1:8765")],
                "scheme": "http",
                "client": ("127.0.0.1", 12345),
            },
            receive,
            send,
        )
        assert sent[0]["status"] == 408
        assert (await exchange(app, "/"))[0] == 200

    asyncio.run(run())
