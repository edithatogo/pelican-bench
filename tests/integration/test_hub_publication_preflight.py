from __future__ import annotations

import runpy
import shutil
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
            if kwargs["repo_type"] == "space":
                assert kwargs["space_sdk"] == "static"
            events.append(f"create:{kwargs['repo_id']}")

        def upload_folder(self, **kwargs: object) -> None:
            if kwargs["repo_id"] == "edithatogo/pelican-bench-explorer":
                assert set(kwargs["allow_patterns"]) == {
                    "README.md",
                    "index.html",
                    "explorer.mjs",
                    "styles.css",
                }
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
    monkeypatch.setattr(sys, "argv", ["setup_huggingface.py", "--apply", "--target", "explorer"])
    with pytest.raises(SystemExit, match="publication was not attempted"):
        main()
    assert events == []


@pytest.mark.parametrize("mode", ["--apply", "--audit-only"])
@pytest.mark.parametrize("target", ["dataset", "explorer"])
def test_successful_preflight_preserves_explicit_publication_flow(
    root: Path, monkeypatch: pytest.MonkeyPatch, mode: str, target: str
) -> None:
    events: list[str] = []
    main = _publisher(root, monkeypatch, events)
    exports: list[str] = []

    def run(command: list[str], *, cwd: Path, check: bool) -> None:
        assert cwd == root and check
        assert command[0] == "/fixture/uv"
        if command[1] == "export":
            assert {"--locked", "--no-dev", "--no-emit-project"} <= set(command)
            assert command[command.index("--extra") + 1] == "hub"
            exports.append(command[-1])
            events.append("export")
        else:
            assert {"--strict", "--disable-pip", "--require-hashes"} <= set(command)
            assert "pip-audit==2.10.1" in command
            assert command[-1] == exports[0]
            events.append("audit")

    monkeypatch.setattr(main.__globals__["subprocess"], "run", run)
    monkeypatch.setattr(
        sys, "argv", ["setup_huggingface.py", mode, "--target", target, "--target", target]
    )
    assert main() == 0
    if mode == "--audit-only":
        assert events == ["export", "audit"]
    else:
        assert events[:4] == ["export", "audit", "client", "auth"]
        repo_id = main.__globals__["TARGETS"][target][1]
        assert events[4:] == [f"create:{repo_id}", f"upload:{repo_id}"]


@pytest.mark.parametrize("mode", ["--apply", "--audit-only"])
def test_openenv_placeholder_fails_before_audit_or_authentication(root, monkeypatch, mode):
    events: list[str] = []
    main = _publisher(root, monkeypatch, events)

    def unexpected(*args, **kwargs):
        raise AssertionError("ineligible target reached the dependency audit")

    monkeypatch.setattr(main.__globals__["subprocess"], "run", unexpected)
    monkeypatch.setattr(sys, "argv", ["setup_huggingface.py", mode, "--target", "openenv"])
    with pytest.raises(SystemExit, match="transport placeholder"):
        main()
    assert events == []


@pytest.mark.parametrize(
    "change", ["runtime", "duplicate-sdk", "build-command", "missing", "requirements", "symlink"]
)
def test_static_surface_cannot_reintroduce_an_unaudited_runtime(
    root, tmp_path, monkeypatch, change
):
    events: list[str] = []
    main = _publisher(root, monkeypatch, events)
    folder = tmp_path / "space"
    shutil.copytree(root / "hf/space", folder)
    if change in {"runtime", "duplicate-sdk", "build-command"}:
        path = folder / "README.md"
        replacement = {
            "runtime": "sdk: gradio",
            "duplicate-sdk": "sdk: static\nsdk: gradio",
            "build-command": "sdk: static\napp_build_command: npm install",
        }[change]
        path.write_text(path.read_text().replace("sdk: static", replacement))
    elif change == "missing":
        (folder / "index.html").unlink()
    elif change == "requirements":
        (folder / "requirements.txt").write_text("gradio\n")
    else:
        (folder / "explorer.mjs").unlink()
        (folder / "explorer.mjs").symlink_to(root / "hf/space/explorer.mjs")
    monkeypatch.setitem(main.__globals__, "ROOT", tmp_path)
    main.__globals__["TARGETS"]["explorer"] = ("space", "fixture/explorer", folder)
    monkeypatch.setattr(sys, "argv", ["setup_huggingface.py", "--apply", "--target", "explorer"])
    with pytest.raises(SystemExit, match="publication was not attempted"):
        main()
    assert events == []
