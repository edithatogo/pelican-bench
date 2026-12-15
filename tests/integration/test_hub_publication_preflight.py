from __future__ import annotations

import json
import runpy
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

pytestmark = pytest.mark.integration


def _publisher(root: Path, monkeypatch: pytest.MonkeyPatch, events: list[str]):
    namespace = runpy.run_path(str(root / "scripts/setup_huggingface.py"))
    uploaded: dict[str, Path] = {}

    class FakeHfApi:
        revision = "b" * 40

        def __init__(self) -> None:
            events.append("client")

        def whoami(self) -> dict[str, str]:
            events.append("auth")
            return {"name": "edithatogo"}

        def create_repo(self, **kwargs: object) -> None:
            if kwargs["repo_type"] == "space":
                assert kwargs["space_sdk"] == "static"
            events.append(f"create:{kwargs['repo_id']}")

        def repo_info(self, **kwargs):
            return SimpleNamespace(sha="a" * 40, private=False)

        def list_repo_files(self, **kwargs):
            return list(uploaded) if kwargs["revision"] == self.revision else []

        def upload_folder(self, **kwargs: object):
            if kwargs["repo_id"] == "edithatogo/pelican-bench-explorer":
                assert set(kwargs["allow_patterns"]) == {
                    "README.md",
                    "index.html",
                    "explorer.mjs",
                    "styles.css",
                    "publication-manifest.json",
                }
            assert kwargs["parent_commit"] == "a" * 40
            folder = Path(kwargs["folder_path"])
            uploaded.update({name: folder / name for name in kwargs["allow_patterns"]})
            events.append(f"upload:{kwargs['repo_id']}")
            return SimpleNamespace(oid=self.revision)

    hub = ModuleType("huggingface_hub")
    hub.HfApi = FakeHfApi

    def download(**kwargs):
        assert kwargs["revision"] == FakeHfApi.revision and kwargs["force_download"]
        return str(uploaded[kwargs["filename"]])

    hub.hf_hub_download = download
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    monkeypatch.setattr(namespace["shutil"], "which", lambda _name: "/fixture/uv")
    namespace["main"].__globals__["publication_source_commit"] = lambda _targets: "a" * 40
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


@pytest.mark.parametrize("failure", ["identity", "visibility", "unmanaged", "readback"])
def test_publication_guards_never_emit_false_success(root, tmp_path, monkeypatch, failure):
    events: list[str] = []
    main = _publisher(root, monkeypatch, events)
    monkeypatch.setattr(main.__globals__["subprocess"], "run", lambda *_a, **_kw: None)
    api = sys.modules["huggingface_hub"].HfApi
    if failure == "identity":
        monkeypatch.setattr(api, "whoami", lambda _self: {"name": "somebody-else"})
    elif failure == "visibility":
        monkeypatch.setattr(
            api, "repo_info", lambda _self, **_kw: SimpleNamespace(sha="a" * 40, private=True)
        )
    elif failure == "unmanaged":
        monkeypatch.setattr(
            api, "list_repo_files", lambda _self, **_kw: ["private-responses.jsonl"]
        )
    else:
        original = api.list_repo_files
        monkeypatch.setattr(
            api,
            "list_repo_files",
            lambda self, **kw: (
                ["unmanaged"] if kw["revision"] == "b" * 40 else original(self, **kw)
            ),
        )
    output = tmp_path / "receipt"
    monkeypatch.setattr(
        sys,
        "argv",
        ["setup_huggingface.py", "--apply", "--target", "dataset", "--output", str(output)],
    )
    with pytest.raises(SystemExit):
        main()
    if failure != "readback":
        assert not any(event.startswith("upload:") for event in events)
    assert not (output / "dataset-receipt.json").exists()


def test_verified_receipts_keep_revision_identity_when_a_later_attempt_fails(
    root, tmp_path, monkeypatch
):
    events: list[str] = []
    main = _publisher(root, monkeypatch, events)
    monkeypatch.setattr(main.__globals__["subprocess"], "run", lambda *_a, **_kw: None)
    output = tmp_path / "receipts"
    monkeypatch.setattr(
        sys,
        "argv",
        ["setup_huggingface.py", "--apply", "--target", "dataset", "--output", str(output)],
    )
    assert main() == 0
    receipt = output / f"dataset-{'b' * 40}-receipt.json"
    retained = receipt.read_bytes()
    assert json.loads(retained)["remote_revision"] == "b" * 40
    assert main() == 0
    assert receipt.read_bytes() == retained
    api = sys.modules["huggingface_hub"].HfApi
    monkeypatch.setattr(api, "revision", "c" * 40)
    assert main() == 0
    later = output / f"dataset-{'c' * 40}-receipt.json"
    later_retained = later.read_bytes()
    assert json.loads(later_retained)["remote_revision"] == "c" * 40
    monkeypatch.setattr(api, "whoami", lambda _self: {"name": "someone-else"})
    with pytest.raises(SystemExit, match="edithatogo account"):
        main()
    assert {path.name: path.read_bytes() for path in output.iterdir()} == {
        receipt.name: retained,
        later.name: later_retained,
    }


def test_conflicting_retained_publication_receipt_is_not_overwritten(root, tmp_path, monkeypatch):
    events: list[str] = []
    main = _publisher(root, monkeypatch, events)
    monkeypatch.setattr(main.__globals__["subprocess"], "run", lambda *_a, **_kw: None)
    receipt = tmp_path / f"dataset-{'b' * 40}-receipt.json"
    receipt.write_text("retained conflicting evidence\n")
    monkeypatch.setattr(
        sys,
        "argv",
        ["setup_huggingface.py", "--apply", "--target", "dataset", "--output", str(tmp_path)],
    )
    with pytest.raises(SystemExit, match="existing evidence was not overwritten"):
        main()
    assert receipt.read_text() == "retained conflicting evidence\n"


def test_prepare_only_exports_public_snapshot_without_authentication(root, tmp_path, monkeypatch):
    events: list[str] = []
    main = _publisher(root, monkeypatch, events)
    monkeypatch.setattr(main.__globals__["subprocess"], "run", lambda *_a, **_kw: None)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "setup_huggingface.py",
            "--prepare-only",
            "--target",
            "dataset",
            "--output",
            str(tmp_path),
        ],
    )
    assert main() == 0
    assert events == []
    assert (tmp_path / "dataset/data/public-tasks.jsonl").is_file()
    assert (tmp_path / "dataset/publication-manifest.json").is_file()
    with pytest.raises(SystemExit, match="not empty"):
        main()


def test_publication_source_commit_rejects_untracked_and_dirty_sources(root, tmp_path, monkeypatch):
    function = runpy.run_path(str(root / "scripts/setup_huggingface.py"))[
        "publication_source_commit"
    ]
    monkeypatch.setitem(function.__globals__, "ROOT", tmp_path)
    monkeypatch.setitem(
        function.__globals__, "SURFACE_SOURCES", {"dataset": {"README.md": "README.md"}}
    )
    git = shutil.which("git")
    assert git

    def run(*args):
        return subprocess.run(
            [git, *args], cwd=tmp_path, check=True, capture_output=True, text=True
        ).stdout.strip()

    run("init")
    run("config", "user.name", "Publication test")
    run("config", "user.email", "test@example.invalid")
    (tmp_path / "tracked").write_text("fixture")
    run("add", "tracked")
    run("commit", "-m", "fixture")
    (tmp_path / "README.md").write_text("snapshot")
    with pytest.raises(subprocess.CalledProcessError):
        function(["dataset"])
    run("add", "README.md")
    run("commit", "-m", "snapshot")
    assert function(["dataset"]) == run("rev-parse", "HEAD")
    (tmp_path / "README.md").write_text("unreviewed change")
    with pytest.raises(SystemExit, match="Commit the selected"):
        function(["dataset"])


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
    root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str, target: str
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
        sys,
        "argv",
        [
            "setup_huggingface.py",
            mode,
            "--target",
            target,
            "--target",
            target,
            "--output",
            str(tmp_path / "receipts"),
        ],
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
    with pytest.raises(SystemExit, match="OpenEnv deployment is held"):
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
