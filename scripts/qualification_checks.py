"""Explicit synthetic-qualification checks that survive Python optimization."""

from __future__ import annotations


def require(condition: object) -> None:
    """Fail a qualification check without relying on removable assertion statements."""
    if not condition:
        raise AssertionError("synthetic qualification check failed")
