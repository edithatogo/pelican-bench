from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/sync_conductor_install.py"
SPEC = importlib.util.spec_from_file_location("sync_conductor_install", SCRIPT)
assert SPEC and SPEC.loader
conductor_install = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(conductor_install)
GIT = shutil.which("git")
assert GIT


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(  # nosec B603
        [GIT, "-C", str(root), *args], text=True, stderr=subprocess.STDOUT
    ).strip()


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def inventory_digest(value: dict[str, str]) -> str:
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_reviewed_lock(root: Path, previous: str | None = None) -> dict:
    plugin = root / conductor_install.PLUGIN_PATH
    commit = git(plugin, "rev-parse", "HEAD")
    sources = {
        path: digest((plugin / path).read_bytes()) for path in git(plugin, "ls-files").splitlines()
    }
    adapters = {
        f".agents/skills/{name}/SKILL.md": digest(
            (root / f".agents/skills/{name}/SKILL.md").read_bytes()
        )
        for name in conductor_install.SKILLS
    }
    review_path = ".conductor/vendor/REVIEW.json"
    review = {
        "schema_version": 1,
        "decision": "accepted",
        "from_commit": previous or commit,
        "to_commit": commit,
        "upstream_snapshot_sha256": inventory_digest(sources),
        "adapter_snapshot_sha256": inventory_digest(adapters),
        "reviewer": {"kind": "agent", "identity": "independent-fixture-reviewer"},
        "independent": True,
        "summary": "Synthetic review fixture; no external approval is represented.",
    }
    write_json(root / review_path, review)
    lock = {
        "schema_version": 2,
        "name": "conductor",
        "repository": conductor_install.UPSTREAM.removesuffix(".git"),
        "installation": "workspace-pinned-git-submodule",
        "commit": commit,
        "upstream_files_sha256": sources,
        "adapters_sha256": adapters,
        "review": {"path": review_path, "sha256": digest((root / review_path).read_bytes())},
    }
    write_json(root / conductor_install.LOCK_PATH, lock)
    return lock


@pytest.fixture
def installation(tmp_path: Path) -> Path:
    upstream = tmp_path / "upstream"
    root = tmp_path / "consumer"
    for directory in (upstream, root):
        directory.mkdir()
        git(directory, "-c", "init.defaultBranch=main", "init", "--quiet")
        git(directory, "config", "user.name", "Fixture author")
        git(directory, "config", "user.email", "fixture@example.invalid")
        git(directory, "config", "commit.gpgsign", "false")
    for name in conductor_install.SKILLS:
        source = upstream / "skills" / name / "SKILL.md"
        source.parent.mkdir(parents=True)
        source.write_text(f"# {name}\nPreserve source constraints.\n")
    catalog = upstream / "skills/conductor-setup/assets/catalog.md"
    catalog.parent.mkdir()
    catalog.write_text("# Catalogue\nReviewed source links.\n")
    (upstream / "VERSION").write_text("0.4.1\n")
    git(upstream, "add", ".")
    git(upstream, "commit", "--quiet", "-m", "fixture source")
    git(
        root,
        "-c",
        "protocol.file.allow=always",
        "submodule",
        "add",
        "--quiet",
        str(upstream),
        conductor_install.PLUGIN_PATH,
    )
    plugin = root / conductor_install.PLUGIN_PATH
    git(plugin, "config", "user.name", "Fixture author")
    git(plugin, "config", "user.email", "fixture@example.invalid")
    git(plugin, "config", "commit.gpgsign", "false")
    git(plugin, "remote", "set-url", "origin", conductor_install.UPSTREAM)
    git(
        root,
        "config",
        "--file",
        ".gitmodules",
        "submodule..agents/plugins/conductor.url",
        conductor_install.UPSTREAM,
    )
    git(root, "config", "submodule..agents/plugins/conductor.url", conductor_install.UPSTREAM)
    commit = git(plugin, "rev-parse", "HEAD")
    for name in conductor_install.SKILLS:
        adapter = root / ".agents/skills" / name / "SKILL.md"
        adapter.parent.mkdir(parents=True)
        adapter.write_text(
            f'---\nname: {name}\nmetadata:\n  version: "fixture.1"\n'
            f'  upstream_commit: "{commit}"\n---\n\n'
            "# Local adapter\nPreserve local benchmark and rights requirements.\n"
        )
    write_reviewed_lock(root)
    git(root, "add", ".")
    git(root, "commit", "--quiet", "-m", "reviewed fixture installation")
    return root


def advance_source(root: Path) -> tuple[str, str]:
    plugin = root / conductor_install.PLUGIN_PATH
    before = git(plugin, "rev-parse", "HEAD")
    source = plugin / "skills/conductor-setup/assets/catalog.md"
    source.write_text("# Catalogue\nChanged source links requiring review.\n")
    git(plugin, "add", ".")
    git(plugin, "commit", "--quiet", "-m", "upstream catalogue update")
    git(root, "add", conductor_install.PLUGIN_PATH)
    return before, git(plugin, "rev-parse", "HEAD")


def test_complete_reviewed_installation_passes(installation: Path) -> None:
    assert conductor_install.verify(installation) == []


def test_bot_gitlink_update_requires_reconciliation(installation: Path) -> None:
    advance_source(installation)
    assert any("gitlink" in error for error in conductor_install.verify(installation))


def test_proposal_is_read_only_and_does_not_claim_acceptance(installation: Path) -> None:
    before, after = advance_source(installation)
    paths = [
        installation / conductor_install.LOCK_PATH,
        *installation.glob(".agents/skills/*/SKILL.md"),
    ]
    original = {str(path): path.read_bytes() for path in paths}
    proposal = conductor_install.proposal(installation)
    assert proposal["status"] == "review_required"
    assert proposal["current_commit"] == before
    assert proposal["candidate_commit"] == after
    assert proposal["changed_upstream_paths"] == ["skills/conductor-setup/assets/catalog.md"]
    assert len(proposal["upstream_diff_sha256"]) == 64
    assert {str(path): path.read_bytes() for path in paths} == original
    assert conductor_install.verify(installation)


def test_metadata_only_repin_is_rejected(installation: Path) -> None:
    before, after = advance_source(installation)
    lock_path = installation / conductor_install.LOCK_PATH
    lock = json.loads(lock_path.read_text())
    lock["commit"] = after
    write_json(lock_path, lock)
    for path in installation.glob(".agents/skills/*/SKILL.md"):
        path.write_text(path.read_text().replace(before, after))
    errors = conductor_install.verify(installation)
    assert any("upstream file" in error for error in errors)
    assert any("adapter" in error for error in errors)
    assert any("review" in error for error in errors)


def test_local_adaptation_is_not_silently_blessed(installation: Path) -> None:
    path = installation / ".agents/skills/conductor-implement/SKILL.md"
    path.write_text(
        path.read_text().replace(
            "Preserve local benchmark and rights requirements.", "Drop local requirements."
        )
    )
    assert any("adapter" in error for error in conductor_install.verify(installation))
    lock_path = installation / conductor_install.LOCK_PATH
    lock = json.loads(lock_path.read_text())
    lock["adapters_sha256"][str(path.relative_to(installation))] = digest(path.read_bytes())
    write_json(lock_path, lock)
    assert any("review" in error for error in conductor_install.verify(installation))


@pytest.mark.parametrize("change", ["changed", "untracked", "missing", "symlink"])
def test_unclean_upstream_is_rejected(installation: Path, change: str) -> None:
    plugin = installation / conductor_install.PLUGIN_PATH
    path = plugin / "skills/conductor-review/SKILL.md"
    if change == "changed":
        path.write_text("changed source")
    elif change == "untracked":
        (plugin / "skills/unreviewed.md").write_text("new source")
    elif change == "missing":
        path.unlink()
    else:
        path.unlink()
        path.symlink_to(plugin / "skills/conductor-status/SKILL.md")
    assert conductor_install.verify(installation)


def test_wrong_upstream_origin_is_rejected(installation: Path) -> None:
    git(
        installation / conductor_install.PLUGIN_PATH,
        "remote",
        "set-url",
        "origin",
        "https://example.invalid/conductor.git",
    )
    assert any("origin" in error for error in conductor_install.verify(installation))


def test_wrong_declared_source_is_rejected(installation: Path) -> None:
    git(
        installation,
        "config",
        "--file",
        ".gitmodules",
        "submodule..agents/plugins/conductor.url",
        "https://example.invalid/conductor.git",
    )
    assert any(".gitmodules" in error for error in conductor_install.verify(installation))


def test_unstaged_checkout_does_not_become_update_authority(installation: Path) -> None:
    before, _ = advance_source(installation)
    git(installation / conductor_install.PLUGIN_PATH, "checkout", "--quiet", "--detach", before)
    assert any("indexed gitlink" in error for error in conductor_install.verify(installation))


def test_review_path_cannot_leave_repository(installation: Path) -> None:
    path = installation / conductor_install.LOCK_PATH
    lock = json.loads(path.read_text())
    lock["review"]["path"] = "../external-review.json"
    write_json(path, lock)
    assert any(
        "unsafe provenance path" in error for error in conductor_install.verify(installation)
    )


def test_non_utf8_adapter_is_reported_as_failure(installation: Path) -> None:
    (installation / ".agents/skills/conductor-review/SKILL.md").write_bytes(b"\xff")
    assert any(
        "cannot read local adapter" in error for error in conductor_install.verify(installation)
    )


def test_uninitialized_directory_cannot_borrow_parent_git_identity(installation: Path) -> None:
    shutil.rmtree(installation / conductor_install.PLUGIN_PATH)
    (installation / conductor_install.PLUGIN_PATH).mkdir()
    assert any("initialized" in error for error in conductor_install.verify(installation))


def test_upstream_inventory_cannot_omit_an_asset(installation: Path) -> None:
    path = installation / conductor_install.LOCK_PATH
    lock = json.loads(path.read_text())
    del lock["upstream_files_sha256"]["skills/conductor-setup/assets/catalog.md"]
    write_json(path, lock)
    assert any("upstream file" in error for error in conductor_install.verify(installation))


def test_pin_in_body_cannot_replace_frontmatter_pin(installation: Path) -> None:
    path = installation / ".agents/skills/conductor-review/SKILL.md"
    content = path.read_text()
    pin = next(line for line in content.splitlines() if "upstream_commit" in line)
    path.write_text(content.replace(pin + "\n", "") + "\n" + pin + "\n")
    write_reviewed_lock(installation)
    assert any("frontmatter" in error for error in conductor_install.verify(installation))


@pytest.mark.parametrize(
    "field,value",
    [
        ("decision", "pending"),
        ("independent", False),
        ("reviewer", {"kind": "agent", "identity": ""}),
    ],
)
def test_unaccepted_or_unidentified_review_is_rejected(
    installation: Path, field: str, value: object
) -> None:
    path = installation / ".conductor/vendor/REVIEW.json"
    review = json.loads(path.read_text())
    review[field] = value
    write_json(path, review)
    lock_path = installation / conductor_install.LOCK_PATH
    lock = json.loads(lock_path.read_text())
    lock["review"]["sha256"] = digest(path.read_bytes())
    write_json(lock_path, lock)
    assert any("review" in error for error in conductor_install.verify(installation))


def test_refresh_initializes_indexed_pin_and_preserves_local_adapters(installation: Path) -> None:
    before, after = advance_source(installation)
    for path in installation.glob(".agents/skills/*/SKILL.md"):
        path.write_text(path.read_text().replace(before, after))
    write_reviewed_lock(installation, before)
    git(installation, "add", ".")
    git(installation / conductor_install.PLUGIN_PATH, "checkout", "--quiet", "--detach", before)
    scripts = installation / "scripts"
    scripts.mkdir()
    shutil.copyfile(SCRIPT, scripts / SCRIPT.name)
    refresh = SCRIPT.with_name("refresh_conductor.sh")
    shutil.copyfile(refresh, scripts / refresh.name)
    adapters_before = {
        str(path): path.read_bytes() for path in installation.glob(".agents/skills/*/SKILL.md")
    }
    bash = shutil.which("bash")
    assert bash
    process = subprocess.run(  # nosec B603
        [bash, str(scripts / refresh.name)],
        cwd=installation,
        capture_output=True,
        text=True,
        check=False,
    )
    assert process.returncode == 0, process.stdout + process.stderr
    assert git(installation / conductor_install.PLUGIN_PATH, "rev-parse", "HEAD") == after
    assert {
        str(path): path.read_bytes() for path in installation.glob(".agents/skills/*/SKILL.md")
    } == adapters_before


def test_cli_reports_malformed_lock_without_traceback(installation: Path) -> None:
    scripts = installation / "scripts"
    scripts.mkdir()
    shutil.copyfile(SCRIPT, scripts / SCRIPT.name)
    (installation / conductor_install.LOCK_PATH).write_text("not json\n")
    process = subprocess.run(  # nosec B603
        [sys.executable, str(scripts / SCRIPT.name), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert process.returncode != 0
    assert "Traceback" not in process.stdout + process.stderr
