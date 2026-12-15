#!/usr/bin/env python3
"""Qualify the synthetic collection UI over real loopback HTTP; never deploy it."""

from __future__ import annotations

import argparse
import contextlib
import http.client
import importlib.metadata
import json
import os
import platform
import secrets
import socket
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image
from qualification_checks import require as _require

from pelicanbench.human_collection_http_v2 import CollectionHTTPPolicy, HumanCollectionHTTPV2
from pelicanbench.human_collection_v2 import ConsentDocument, HumanCollectionV2
from pelicanbench.human_study_exchange import prepare_human_calibration_study
from pelicanbench.io import file_hash, read_json, write_json
from pelicanbench.optional_runtime import verify_json_runtime

ROOT = Path(__file__).resolve().parents[1]


RESPONSES = {
    "blind-recognition": {
        "animal_open_text": "synthetic bird",
        "mobile_object_open_text": "synthetic bicycle",
        "relation_open_text": "synthetic riding relation",
        "recognition_confidence": 80,
    },
    "prompt-aware-criteria": {
        "animal_defects": "synthetic response",
        "object_defects": "synthetic response",
        "interaction_defects": "synthetic response",
        "animal_rating_1_to_5": 4,
        "object_rating_1_to_5": 4,
        "interaction_rating_1_to_5": 4,
        "criterion_confidence": 80,
    },
    "pairwise-preference": {"pairwise_winner": "tie"},
}


@dataclass
class SyntheticExercise:
    """Only generated example material; no raw secret enters a public receipt."""

    app: HumanCollectionHTTPV2
    service: HumanCollectionV2
    origin: str
    operator: str = field(repr=False)
    invitations: list[str] = field(repr=False)
    clock: list[float]


def prepare(output: Path, origin: str) -> SyntheticExercise:
    """Create a fresh private demonstration directory, never accept an external study."""
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    media = output / "images"
    media.mkdir()
    candidates, artifacts = [], []
    for index in range(2):
        path = media / f"synthetic-{index}.png"
        Image.new("RGB", (64, 64), (50 + 70 * index, 90, 120)).save(path)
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
                "sha256": file_hash(path),
                "byte_length": path.stat().st_size,
                "media_type": "image/png",
                "prompt": "A synthetic private prompt for this exercise.",
            }
        )
    protocol, governance = output / "protocol.md", output / "governance.json"
    protocol.write_text("Synthetic HTTP exercise. No participant-study authority.\n")
    write_json(governance, {"synthetic_only": True, "collection_authorized": False})
    bundle = output / "prepared"
    prepared = prepare_human_calibration_study(
        candidates,
        {
            "schema_version": "1.1.0",
            "seed": 17,
            "target_artifacts": 2,
            "duplicate_fraction": 0.0,
            "stage_order": list(RESPONSES),
            "panels": [
                {
                    "panel_id": "public",
                    "ratings_per_artifact": 2,
                    "stages": list(RESPONSES),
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
    clock = [time.time()]
    operator = secrets.token_urlsafe(32)
    service = HumanCollectionV2.create(
        directory=output / "private-store",
        bundle_directory=bundle,
        expected_manifest_hash=prepared["manifest_hash"],
        consent=ConsentDocument(
            "synthetic-consent-v2",
            "This is a local technical exercise using generated images. "
            "Submit fictional answers only. You may erase them using the withdrawal code. "
            "No participant research is authorized by this exercise.",
            session_seconds=3600,
            idle_seconds=900,
            withdrawal_seconds=86400,
        ),
        server_key=secrets.token_bytes(32),
        pseudonym_key=secrets.token_bytes(32),
        operator_token=operator,
        clock=lambda: clock[0],
    )
    plan = read_json(bundle / "restricted/study-plan.json")
    slots = sorted({row["rater_slot"] for row in plan["assignments"]})
    invitations = [
        service.invite(operator, participant_reference=str(uuid.uuid4()), rater_slots=[slot])
        for slot in slots
    ]
    app = HumanCollectionHTTPV2(
        service,
        assets=ROOT / "hf/human-calibration/collection-v2",
        policy=CollectionHTTPPolicy(origin=origin, enabled=True),
    )
    return SyntheticExercise(app, service, origin, operator, invitations, clock)


def http_call(
    origin: str,
    path: str,
    *,
    token: str | None = None,
    value: Any = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], Any]:
    """No proxies or redirects; capabilities are never placed in a request target."""
    port = int(origin.rsplit(":", 1)[1])
    request_headers = {"Origin": origin, **(headers or {})}
    if token is not None:
        request_headers["Authorization"] = "Bearer " + token
    payload = None if value is None else json.dumps(value).encode()
    if payload is not None:
        request_headers["Content-Type"] = "application/json"
    with contextlib.closing(http.client.HTTPConnection("127.0.0.1", port, timeout=10)) as client:
        client.request(
            "GET" if payload is None else "POST", path, body=payload, headers=request_headers
        )
        response = client.getresponse()
        raw = response.read(1_048_577)
        if len(raw) > 1_048_576:
            raise ValueError("synthetic HTTP response exceeds the qualification bound")
        result = (
            json.loads(raw) if response.getheader("content-type") == "application/json" else raw
        )
        return response.status, dict(response.getheaders()), result


def replay(exercise: SyntheticExercise) -> dict[str, Any]:
    """Exercise real HTTP against two generated identities and canonical validators."""
    origin = exercise.origin
    status, headers, _ = http_call(origin, "/")
    _require(status == 200 and headers["cache-control"] == "no-store")
    _require(
        http_call(
            origin,
            "/api/consent",
            token=exercise.invitations[0],
            headers={"Origin": "https://unrelated.invalid"},
        )[0]
        == 403
    )
    _require(http_call(origin, "/api/consent?token=synthetic")[0] == 400)
    _require(http_call(origin, "/api/export", token=exercise.operator)[0] == 404)
    grants = []
    for invitation in exercise.invitations:
        _require(http_call(origin, "/api/assignments", token=invitation)[0] == 403)
        status, _, document = http_call(origin, "/api/consent", token=invitation)
        _require(status == 200)
        status, _, grant = http_call(
            origin,
            "/api/consent",
            token=invitation,
            value={
                "version": document["version"],
                "document_hash": document["sha256"],
                "accepted": True,
                "request_nonce": str(uuid.uuid4()),
            },
        )
        _require(status == 200)
        grants.append(grant)
    first_owned = http_call(origin, "/api/assignments", token=grants[0]["session_token"])[2][
        "assignment_ids"
    ]
    _require(
        http_call(origin, "/api/assignments/" + first_owned[0], token=grants[1]["session_token"])[0]
        == 403
    )
    written = 0
    image_checks = 0
    for grant in grants:
        token = grant["session_token"]
        identifiers = http_call(origin, "/api/assignments", token=token)[2]["assignment_ids"]
        for stage, response in RESPONSES.items():
            for identifier in identifiers:
                status, _, view = http_call(origin, "/api/assignments/" + identifier, token=token)
                if status == 403:
                    continue
                _require(status == 200)
                if view["next_stage"] != stage:
                    continue
                if stage == "blind-recognition":
                    _require(view["prompt"] is None)
                    status, _, image = http_call(
                        origin,
                        f"/api/assignments/{identifier}/media/{view['image_ids'][0]}",
                        token=token,
                    )
                    _require(status == 200 and image.startswith(b"\x89PNG"))
                    image_checks += 1
                status, _, _ = http_call(
                    origin,
                    f"/api/assignments/{identifier}/responses",
                    token=token,
                    value={"stage": stage, "response": response},
                )
                _require(status == 200)
                written += 1
    exported = exercise.service.export(exercise.operator)
    _require(exported["validation"]["complete"])
    _require(len(exported["rows"]) == written)
    exercise.clock[0] += 3601
    _require(http_call(origin, "/api/assignments", token=grants[0]["session_token"])[0] == 403)
    status, _, receipt = http_call(
        origin, "/api/withdraw", token=grants[0]["withdrawal_token"], value={}
    )
    _require(status == 200 and receipt["responses_erased"] > 0)
    _require(
        http_call(origin, "/api/withdraw", token=grants[0]["withdrawal_token"], value={})[2]
        == receipt
    )
    remaining = exercise.service.export(exercise.operator)
    _require(len(remaining["rows"]) + receipt["responses_erased"] == written)
    return {
        "schema_version": "pelicanbench.human-http-qualification.v2",
        "passed": True,
        "evidence_level": "E2",
        "real_http_loopback": True,
        "synthetic_only": True,
        "real_participants": 0,
        "model_calls": 0,
        "collection_authorized": False,
        "production_qualified": False,
        "native_assistive_technology_qualified": False,
        "synthetic_response_count": written,
        "owned_png_reads": image_checks,
        "remaining_other_owner_rows": len(remaining["rows"]),
        "checks": [
            "real-HTTP-consent-and-canonical-return-validation",
            "owned-media-and-session-isolation",
            "blind-prompt-boundary",
            "cross-origin-rejection",
            "query-credential-rejection",
            "operator-HTTP-routes-absent",
            "clock-controlled-expiry-over-HTTP",
            "withdrawal-after-session-expiry",
            "idempotent-withdrawal",
            "other-owner-preserved",
        ],
        "runtime": {
            "python": platform.python_version(),
            "uvicorn": importlib.metadata.version("uvicorn"),
        },
        "source_files": [
            {"path": path, "sha256": file_hash(ROOT / path)}
            for path in (
                "src/pelicanbench/human_collection_http_v2.py",
                "src/pelicanbench/human_collection_v2.py",
                "hf/human-calibration/collection-v2/index.html",
                "hf/human-calibration/collection-v2/app.js",
                "hf/human-calibration/collection-v2/style.css",
                "scripts/qualify_human_collection_http_v2.py",
                "scripts/qualification_checks.py",
            )
        ],
    }


def main() -> None:
    if not __debug__:
        raise RuntimeError("qualification assertions require normal, unoptimized Python")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--enable-synthetic-loopback", action="store_true")
    parser.add_argument("--serve-for-browser", action="store_true")
    arguments = parser.parse_args()
    if not arguments.enable_synthetic_loopback:
        parser.error(
            "the interface is closed by default; explicitly enable the synthetic loopback exercise"
        )
    runtime = verify_json_runtime()
    import uvicorn

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        origin = f"http://127.0.0.1:{listener.getsockname()[1]}"
        exercise = prepare(arguments.output.absolute(), origin)
        server = uvicorn.Server(
            uvicorn.Config(
                exercise.app,
                host="127.0.0.1",
                port=listener.getsockname()[1],
                http="h11",
                ws="none",
                lifespan="off",
                access_log=False,
                log_config=None,
                log_level="critical",
                proxy_headers=False,
                server_header=False,
                date_header=False,
                timeout_keep_alive=1,
                limit_concurrency=8,
                backlog=8,
                h11_max_incomplete_event_size=8192,
                timeout_graceful_shutdown=5,
            )
        )
        worker = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=False)
        worker.start()
        handoff = arguments.output / "private-browser-handoff.json"
        try:
            deadline = time.monotonic() + 10
            while not server.started and worker.is_alive() and time.monotonic() < deadline:
                time.sleep(0.01)
            if not server.started:
                raise RuntimeError("synthetic HTTP server did not start")
            if arguments.serve_for_browser:
                descriptor = os.open(handoff, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                with os.fdopen(descriptor, "w") as stream:
                    json.dump({"origin": origin, "invitation": exercise.invitations[0]}, stream)
                # The local browser checker removes this private one-time handoff
                # and writes a stop marker. It has no HTTP operator route.
                deadline = time.monotonic() + 300
                while not (arguments.output / "stop").exists() and time.monotonic() < deadline:
                    time.sleep(0.1)
            else:
                receipt = replay(exercise)
                receipt["json_runtime"] = runtime
                write_json(arguments.output / "receipt.json", receipt)
                print(
                    json.dumps(
                        {
                            "passed": True,
                            "receipt": str(arguments.output / "receipt.json"),
                            "synthetic_response_count": receipt["synthetic_response_count"],
                        }
                    )
                )
        finally:
            handoff.unlink(missing_ok=True)
            server.should_exit = True
            worker.join(timeout=10)
            if worker.is_alive():
                raise RuntimeError("synthetic HTTP server did not stop")


if __name__ == "__main__":
    main()
