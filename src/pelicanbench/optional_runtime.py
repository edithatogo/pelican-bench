"""Lazy, stdlib-only compatibility checks for explicitly opted-in UI runtimes."""

from __future__ import annotations

import importlib
import importlib.metadata
from datetime import UTC, date, datetime

REPLACEMENT_VERSION = "3.13.0"
COMPATIBILITY_VERSION = "0.1.0"
MAINTENANCE_END = date(2027, 5, 31)

__all__ = ["verify_json_runtime"]


def verify_json_runtime(*, today: date | None = None) -> dict[str, str | bool]:
    """Check real distributions and imports before any SDK or Gradio import."""
    if (today or datetime.now(UTC).date()) > MAINTENANCE_END:
        raise RuntimeError("temporary JSON replacement maintenance window expired")
    try:
        importlib.metadata.distribution("orjson")
    except importlib.metadata.PackageNotFoundError:
        pass
    else:
        raise RuntimeError("vulnerable orjson distribution must be absent")
    for name, expected in (
        ("meteorjson", REPLACEMENT_VERSION),
        ("meteorjson-orjson", COMPATIBILITY_VERSION),
    ):
        if importlib.metadata.version(name) != expected:
            raise RuntimeError(f"unexpected {name} version")
    replacement = importlib.import_module("meteorjson")
    compatibility = importlib.import_module("orjson")
    if compatibility is not replacement:
        raise RuntimeError("orjson imports do not resolve to the pinned replacement")
    # Benign regression from the primary disclosure: a colliding object key
    # must retain its own name instead of overwriting the preceding admin key.
    if compatibility.loads(b'{"admin":false,"tkim2bobgfja6gmln7n":true}') != {
        "admin": False,
        "tkim2bobgfja6gmln7n": True,
    }:
        raise RuntimeError("JSON key-cache collision regression failed")
    return {
        "orjson_distribution_absent": True,
        "orjson_import_is_meteorjson": True,
        "meteorjson_version": REPLACEMENT_VERSION,
        "compatibility_version": COMPATIBILITY_VERSION,
        "key_cache_regression_passed": True,
        "maintenance_end": MAINTENANCE_END.isoformat(),
    }
