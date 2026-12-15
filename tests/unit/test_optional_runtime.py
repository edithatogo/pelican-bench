"""The optional JSON guard stays lazy and refuses unsupported runtime states."""

import importlib
from datetime import date
from types import SimpleNamespace

import pytest

from pelicanbench import optional_runtime


def absent_distribution(_name):
    raise importlib.metadata.PackageNotFoundError


def versions(name):
    return {"meteorjson": "3.13.0", "meteorjson-orjson": "0.1.0"}[name]


def test_import_does_not_probe_or_load_optional_dependencies(monkeypatch):
    def forbidden_probe(*_args):
        raise AssertionError("optional runtime was probed during import")

    monkeypatch.setattr(importlib.metadata, "distribution", forbidden_probe)
    monkeypatch.setattr(importlib.metadata, "version", forbidden_probe)
    importlib.reload(optional_runtime)


def test_unsafe_distribution_presence_is_rejected(monkeypatch):
    monkeypatch.setattr(importlib.metadata, "distribution", lambda _name: object())
    with pytest.raises(RuntimeError, match="orjson distribution must be absent"):
        optional_runtime.verify_json_runtime(today=date(2026, 12, 15))


def test_unreviewed_replacement_version_is_rejected(monkeypatch):
    monkeypatch.setattr(importlib.metadata, "distribution", absent_distribution)
    monkeypatch.setattr(importlib.metadata, "version", lambda _name: "unreviewed")
    with pytest.raises(RuntimeError, match="unexpected meteorjson version"):
        optional_runtime.verify_json_runtime(today=date(2026, 12, 15))


def test_missing_compatibility_alias_is_rejected(monkeypatch):
    monkeypatch.setattr(importlib.metadata, "distribution", absent_distribution)
    monkeypatch.setattr(importlib.metadata, "version", versions)
    monkeypatch.setattr(importlib, "import_module", lambda _name: object())
    with pytest.raises(RuntimeError, match="imports do not resolve"):
        optional_runtime.verify_json_runtime(today=date(2026, 12, 15))


def test_security_regression_failure_is_rejected(monkeypatch):
    incompatible = SimpleNamespace(loads=lambda _payload: {"admin": True})
    monkeypatch.setattr(importlib.metadata, "distribution", absent_distribution)
    monkeypatch.setattr(importlib.metadata, "version", versions)
    monkeypatch.setattr(importlib, "import_module", lambda _name: incompatible)
    with pytest.raises(RuntimeError, match="key-cache collision regression"):
        optional_runtime.verify_json_runtime(today=date(2026, 12, 15))


def test_expired_maintenance_window_fails_before_imports(monkeypatch):
    def forbidden_probe(*_args):
        raise AssertionError("dependencies must not be loaded after expiry")

    monkeypatch.setattr(importlib.metadata, "distribution", forbidden_probe)
    with pytest.raises(RuntimeError, match="maintenance window expired"):
        optional_runtime.verify_json_runtime(today=date(2027, 6, 1))
