"""Bounded, content-addressed snapshots for the two qualified Hub surfaces.

Only public task definitions are exported. This is a development snapshot, not a
benchmark result, participant collection service or empirically qualified release.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Literal

from .io import content_hash
from .models import BenchmarkTask, StrictModel

Surface = Literal["dataset", "explorer"]
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_TASKS = 1000
SURFACE_SOURCES: dict[Surface, dict[str, str]] = {
    "dataset": {
        "README.md": "hf/dataset/README.md",
        "eval.yaml": "hf/dataset/eval.yaml",
        "LICENSE": "LICENSE",
        "data/public-tasks.jsonl": "benchmark/tasks/public-anchor.jsonl",
        "schemas/benchmark-task.schema.json": "benchmark/schemas/benchmark-task.schema.json",
        "schemas/scorecard.schema.json": "benchmark/schemas/scorecard.schema.json",
        "schemas/run-manifest.schema.json": "benchmark/schemas/run-manifest.schema.json",
    },
    "explorer": {
        name: f"hf/space/{name}"
        for name in ("README.md", "index.html", "explorer.mjs", "styles.css")
    },
}
REPOSITORIES: dict[Surface, tuple[str, str]] = {
    "dataset": ("dataset", "edithatogo/pelican-bench"),
    "explorer": ("space", "edithatogo/pelican-bench-explorer"),
}


class HubFile(StrictModel):
    path: str
    source_path: str
    sha256: str
    size_bytes: int


class HubSnapshot(StrictModel):
    schema_version: Literal["1.0.0"] = "1.0.0"
    surface: Surface
    repository: str
    source_commit: str
    publication_kind: Literal["development-snapshot"] = "development-snapshot"
    evidence_level: Literal["E2"] = "E2"
    empirical_claim: Literal[False] = False
    participant_collection: Literal[False] = False
    files: tuple[HubFile, ...]
    content_digest: str


def _read_source(root: Path, relative: str) -> bytes:
    path = root / relative
    for parent in (path, *path.parents):
        if parent.is_symlink():
            raise ValueError(f"publication source must not traverse a symlink: {relative}")
        if parent == root:
            break
    if not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"publication source is missing or exceeds the byte limit: {relative}")
    data = path.read_bytes()
    if len(data) > MAX_FILE_BYTES:
        raise ValueError(f"publication source exceeds the byte limit: {relative}")
    data.decode("utf-8")
    return data


def _validate_public_tasks(data: bytes) -> None:
    lines = data.decode("utf-8").splitlines()
    if not lines or len(lines) > MAX_TASKS:
        raise ValueError("public task snapshot must contain 1-1000 tasks")
    identities: set[str] = set()
    for line in lines:
        raw = json.loads(line)
        if not isinstance(raw, dict) or raw.get("public") is not True:
            raise ValueError("every exported task must be explicitly public")
        task = BenchmarkTask.model_validate(raw)
        if task.task_id in identities:
            raise ValueError("duplicate public task identity")
        identities.add(task.task_id)


def prepare_hub_snapshot(
    root: str | Path, surface: Surface, source_commit: str
) -> tuple[HubSnapshot, dict[str, bytes]]:
    """Return an explicit export allowlist and its hashes without writing or authenticating."""
    if not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        raise ValueError("source_commit must be an immutable 40-character Git SHA")
    project = Path(root).absolute()
    payload = {
        target: _read_source(project, source)
        for target, source in sorted(SURFACE_SOURCES[surface].items())
    }
    if surface == "dataset":
        _validate_public_tasks(payload["data/public-tasks.jsonl"])
    files = tuple(
        HubFile(
            path=target,
            source_path=SURFACE_SOURCES[surface][target],
            sha256=hashlib.sha256(data).hexdigest(),
            size_bytes=len(data),
        )
        for target, data in payload.items()
    )
    snapshot = HubSnapshot(
        surface=surface,
        repository=REPOSITORIES[surface][1],
        source_commit=source_commit,
        files=files,
        content_digest=content_hash([item.model_dump(mode="json") for item in files]),
    )
    payload["publication-manifest.json"] = (
        json.dumps(snapshot.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"
    ).encode()
    return snapshot, payload


def verify_hub_snapshot(
    snapshot: HubSnapshot, expected: dict[str, bytes], received: dict[str, bytes], revision: str
) -> dict[str, object]:
    """Require exact read-back bytes at one immutable Hub commit before success."""
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("remote revision must be an immutable Hub commit SHA")
    if set(received) - {".gitattributes"} != set(expected):
        raise ValueError("remote file set differs from the reviewed snapshot")
    if any(received[path] != data for path, data in expected.items()):
        raise ValueError("remote file bytes differ from the reviewed snapshot")
    bound_files = {item.path: (item.sha256, item.size_bytes) for item in snapshot.files}
    actual_files = {
        path: (hashlib.sha256(data).hexdigest(), len(data))
        for path, data in expected.items()
        if path != "publication-manifest.json"
    }
    if bound_files != actual_files:
        raise ValueError("payload differs from its publication manifest")
    if snapshot.content_digest != content_hash(
        [item.model_dump(mode="json") for item in snapshot.files]
    ):
        raise ValueError("publication manifest content digest is invalid")
    manifest = HubSnapshot.model_validate_json(expected["publication-manifest.json"])
    if manifest != snapshot:
        raise ValueError("remote publication manifest differs from the reviewed manifest")
    return {
        "schema_version": "1.0.0",
        "surface": snapshot.surface,
        "repository": snapshot.repository,
        "source_commit": snapshot.source_commit,
        "remote_revision": revision,
        "content_digest": snapshot.content_digest,
        "files_verified": len(expected),
        "verification": "immutable-commit-byte-readback",
        "evidence_level": "E2",
        "empirical_claim": False,
        "participant_collection": False,
    }
