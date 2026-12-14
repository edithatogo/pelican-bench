from __future__ import annotations

import runpy
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

pytestmark = pytest.mark.integration


def _publisher(root: Path, monkeypatch: pytest.MonkeyPatch, events: list[str]):
    namespace = runpy.run_path(str(root / "scripts/setup_huggingface.py"))

    class FakeHfApi:
        def __init__(self) -> None:
            events.append("client")

        def whoami(self) -> dict[str, str]:
            events.append("auth")
            return {"name": "fixture"}

        def create_repo(self, **kwargs: object) -> None:
            events.append(f"create:{kwargs['repo_id']}")

        def upload_folder(self, **kwargs: object) -> None:
            events.append(f"upload:{kwargs['repo_id']}")

    hub = ModuleType("huggingface_hub")
    hub.HfApi = FakeHfApi
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    monkeypatch.setattr(namespace["shutil"], "which", lambda _name: "/fixture/uv")
    return namespace["main"]


def test_dry_run_needs_neither_tools_nor_authentication(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    events: list[str] = []
    main = _publisher(root, monkeypatch, events)
    monkeypatch.setattr(main.__globals__["shutil"], "which", lambda _name: None)
    monkeypatch.setattr(sys, "argv", ["setup_huggingface.py"])
    assert main() == 0
    assert events == []
    assert "Dry run only" in capsys.readouterr().out


@pytest.mark.parametrize("failure_step", ["export", "audit", "missing-tool"])
def test_failed_preflight_prevents_all_hub_calls(
    root: Path, monkeypatch: pytest.MonkeyPatch, failure_step: str
) -> None:
    events: list[str] = []
    main = _publisher(root, monkeypatch, events)

    def run(command: list[str], *, cwd: Path, check: bool) -> None:
        assert cwd == root and check
        step = "export" if command[1] == "export" else "audit"
        if step == failure_step:
            raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(main.__globals__["subprocess"], "run", run)
    if failure_step == "missing-tool":
        monkeypatch.setattr(main.__globals__["shutil"], "which", lambda _name: None)
    monkeypatch.setattr(sys, "argv", ["setup_huggingface.py", "--apply"])
    with pytest.raises(SystemExit, match="publication was not attempted"):
        main()
    assert events == []


@pytest.mark.parametrize("mode", ["--apply", "--audit-only"])
def test_successful_preflight_preserves_explicit_publication_flow(
    root: Path, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    events: list[str] = []
    main = _publisher(root, monkeypatch, events)
    exports: list[str] = []

    def run(command: list[str], *, cwd: Path, check: bool) -> None:
        assert cwd == root and check
        assert command[0] == "/fixture/uv"
        if command[1] == "export":
            assert {"--locked", "--no-dev", "--no-emit-project"} <= set(command)
            assert command[command.index("--extra") + 1] == "explorer"
            exports.append(command[-1])
            events.append("export")
        else:
            assert {"--strict", "--disable-pip", "--require-hashes"} <= set(command)
            assert "pip-audit==2.10.1" in command
            assert command[-1] == exports[0]
            events.append("audit")

    monkeypatch.setattr(main.__globals__["subprocess"], "run", run)
    monkeypatch.setattr(sys, "argv", ["setup_huggingface.py", mode])
    assert main() == 0
    if mode == "--audit-only":
        assert events == ["export", "audit"]
    else:
        assert events[:4] == ["export", "audit", "client", "auth"]
        assert events[4:] == [
            f"{operation}:{repo_id}"
            for _repo_type, repo_id, _folder in main.__globals__["TARGETS"]
            for operation in ("create", "upload")
        ]
