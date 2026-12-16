from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract
ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "python_version_qualification", ROOT / "scripts/qualify_python_version.py"
)
assert SPEC is not None and SPEC.loader is not None
qualification = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(qualification)


def _repository(path: Path, environment: dict[str, str]) -> None:
    path.mkdir()
    steps = []
    qualification.fixture_git(path, ["init", "--quiet"], environment, steps)
    (path / "initial.txt").write_text("initial source\n")
    for args in (["add", "."], ["commit", "--quiet", "-m", "initial"], ["tag", "original"]):
        qualification.fixture_git(path, args, environment, steps)


def _identity(path: Path) -> dict[str, bytes]:
    return {
        relative: (path / relative).read_bytes()
        for relative in (".git/HEAD", ".git/index", ".git/refs/tags/original")
    } | {
        p.relative_to(path).as_posix(): p.read_bytes()
        for p in (path / ".git/refs/heads").rglob("*")
        if p.is_file()
    }


def test_hostile_inherited_git_controls_cannot_mutate_ambient_repository(tmp_path, monkeypatch):
    ambient = tmp_path / "ambient"
    clean = qualification.isolated_environment(tmp_path)
    _repository(ambient, clean)
    identity = _identity(ambient)
    hook_directory = tmp_path / "hooks"
    hook_directory.mkdir()
    sentinel = tmp_path / "hook-executed"
    hook = hook_directory / "pre-commit"
    hook.write_text(f"#!/bin/sh\ntouch '{sentinel}'\n")
    hook.chmod(0o700)
    config = tmp_path / "hostile-gitconfig"
    config.write_text(
        f"[core]\n hooksPath = {hook_directory}\n worktree = {ambient}\n"
        "[commit]\n gpgsign = true\n[tag]\n gpgsign = true\n"
    )
    hostile = {
        "GIT_DIR": str(ambient / ".git"),
        "GIT_COMMON_DIR": str(ambient / ".git"),
        "GIT_WORK_TREE": str(ambient),
        "GIT_INDEX_FILE": str(ambient / ".git/index"),
        "GIT_OBJECT_DIRECTORY": str(ambient / ".git/objects"),
        "GIT_CONFIG_GLOBAL": str(config),
        "GIT_CONFIG_SYSTEM": str(config),
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "core.worktree",
        "GIT_CONFIG_VALUE_0": str(ambient),
        "GIT_CONFIG_PARAMETERS": "'core.worktree'='" + str(ambient) + "'",
    }
    for key, value in hostile.items():
        monkeypatch.setenv(key, value)
    isolated = qualification.isolated_environment(tmp_path)
    for name in hostile.keys() - {"GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM"}:
        assert name not in isolated
    assert isolated["GIT_CONFIG_GLOBAL"] == isolated["GIT_CONFIG_SYSTEM"] == os.devnull
    assert isolated["GIT_CONFIG_NOSYSTEM"] == "1"
    fixture = tmp_path / "fixture"
    _repository(fixture, isolated)
    (fixture / "fixture.txt").write_text("fixture-only\n")
    for args in (["add", "."], ["commit", "--quiet", "-m", "fixture"], ["tag", "synthetic"]):
        qualification.fixture_git(fixture, args, isolated, [])
    assert _identity(ambient) == identity
    assert not (ambient / "fixture.txt").exists()
    assert not (ambient / ".git/refs/tags/synthetic").exists()
    assert not sentinel.exists()
    assert (fixture / ".git/refs/tags/synthetic").exists()


@pytest.mark.parametrize("escape", ["parent-worktree", "external-gitdir"])
def test_fixture_identity_is_checked_before_git_writes(tmp_path, escape):
    environment = qualification.isolated_environment(tmp_path)
    ambient = tmp_path / "ambient"
    _repository(ambient, environment)
    identity = _identity(ambient)
    if escape == "parent-worktree":
        fixture = ambient / "child"
        fixture.mkdir()
    else:
        fixture = tmp_path / "redirected"
        fixture.mkdir()
        (fixture / ".git").write_text(f"gitdir: {ambient / '.git'}\n")
    with pytest.raises(ValueError, match="identity escapes"):
        qualification.fixture_git(fixture, ["add", "."], environment, [])
    assert _identity(ambient) == identity


def test_actual_repository_is_never_an_allowed_fixture(tmp_path):
    with pytest.raises(ValueError, match="actual repository"):
        qualification.fixture_git(
            ROOT, ["tag", "forbidden"], qualification.isolated_environment(tmp_path), []
        )
