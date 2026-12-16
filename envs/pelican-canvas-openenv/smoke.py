"""Exercise the transport-neutral adapter in its actual restricted container."""

import hashlib
import importlib.metadata
import json
import os
import platform
from pathlib import Path

from app import environment


def verify_behavior() -> None:
    """Check the adapter contract without asserting host or container isolation."""
    initial = environment.reset()
    assert initial["observation"]["elements"] == {}
    assert initial["observation"]["state_hash"] == ("sha256:" + hashlib.sha256(b"{}").hexdigest())
    assert initial["done"] is False and initial["reward"] == 0.0
    added = environment.step(
        {"type": "add", "id": "probe", "element": {"tag": "rect", "attributes": {"width": 2}}}
    )
    assert added["error"] is None and added["reward"] > 0
    expected_elements = {"probe": {"tag": "rect", "attributes": {"width": 2}}}
    expected_bytes = json.dumps(expected_elements, sort_keys=True, separators=(",", ":")).encode()
    expected_hash = "sha256:" + hashlib.sha256(expected_bytes).hexdigest()
    assert added["observation"]["elements"] == expected_elements
    assert (
        added["observation"]["state_hash"] == expected_hash != initial["observation"]["state_hash"]
    )
    before_rejection = environment.state()
    assert before_rejection == added["observation"]
    rejected = environment.step(
        {"type": "update", "id": "probe", "changes": {"attributes": {"onclick": "alert(1)"}}}
    )
    assert rejected["error"] and rejected["reward"] < 0
    assert rejected["error"].startswith("ValueError:") and "onclick" in rejected["error"]
    assert rejected["observation"] == before_rejection
    assert environment.state() == before_rejection
    undone = environment.step({"type": "undo"})
    assert undone["error"] is None and undone["observation"]["elements"] == {}
    assert undone["observation"]["state_hash"] == initial["observation"]["state_hash"]


def main() -> None:
    uid = os.getuid()
    if uid == 0:
        raise PermissionError("adapter container smoke requires a non-root process")
    verify_behavior()
    root = Path(__file__).parent
    sources = [
        "pyproject.toml",
        "uv.lock",
        "app.py",
        "smoke.py",
        "src/pelicanbench/__init__.py",
        "src/pelicanbench/canvas.py",
        "src/pelicanbench/environments.py",
        "src/pelicanbench/io.py",
        "src/pelicanbench/models.py",
    ]
    print(
        json.dumps(
            {
                "schema_version": "pelicanbench.canvas-adapter-smoke.v1",
                "passed": True,
                "scope": "transport-neutral reset, step, rejection and undo; no renderer or server",
                "python": platform.python_version(),
                "platform": platform.platform(),
                "uid": uid,
                "packages": {
                    distribution.metadata["Name"]: distribution.version
                    for distribution in importlib.metadata.distributions()
                },
                "source_sha256": {
                    source: "sha256:" + hashlib.sha256((root / source).read_bytes()).hexdigest()
                    for source in sources
                },
                "checks": ["reset", "add", "reject-event-handler", "atomic-rejection", "undo"],
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
