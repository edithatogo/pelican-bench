#!/usr/bin/env python3
"""Inspect or verify Conductor updates without overwriting local skill adapters."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil

# The command path is resolved and all arguments are internal constants.
import subprocess  # nosec B404
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_PATH = ".agents/plugins/conductor"
LOCK_PATH = ".conductor/vendor/UPSTREAM.lock.json"
UPSTREAM = "https://github.com/gemini-cli-extensions/conductor.git"
SKILLS = (
    "conductor-setup",
    "conductor-new-track",
    "conductor-implement",
    "conductor-status",
    "conductor-review",
    "conductor-revert",
)
GIT = shutil.which("git")


def git(root: Path, *args: str, strip: bool = True) -> str:
    if GIT is None:
        raise RuntimeError("git executable is unavailable")
    # Fixed Git subcommands; revision arguments are validated full commit IDs.
    output = subprocess.check_output(  # nosec B603
        [GIT, "-C", str(root), *args],
        text=True,
        encoding="utf-8",
        stderr=subprocess.STDOUT,
    )
    return output.strip() if strip else output


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def inventory_sha256(value: dict[str, str]) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def file_bytes(root: Path, relative: str) -> bytes:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError(f"unsafe provenance path: {relative}")
    current = root
    for part in path.parts:
        current /= part
        if current.is_symlink():
            raise ValueError(f"symlink is not an immutable skill file: {relative}")
    if not current.is_file():
        raise ValueError(f"missing skill or provenance file: {relative}")
    return current.read_bytes()


def read_object(root: Path, relative: str) -> dict:
    value = json.loads(file_bytes(root, relative))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {relative}")
    return value


def snapshot(root: Path) -> dict:
    """Bind the indexed Git dependency to its clean checkout and actual file bytes."""
    plugin = root / PLUGIN_PATH
    if not (plugin / ".git").exists():
        raise ValueError("Conductor submodule is not initialized")
    if Path(git(plugin, "rev-parse", "--show-toplevel")).resolve() != plugin.resolve():
        raise ValueError("Conductor submodule is not initialized as its own repository")
    configured = git(
        root, "config", "--file", ".gitmodules", "--get", f"submodule.{PLUGIN_PATH}.url"
    )
    if configured != UPSTREAM:
        raise ValueError("unexpected Conductor source in .gitmodules")
    if git(plugin, "remote", "get-url", "origin") != UPSTREAM:
        raise ValueError("unexpected Conductor submodule origin")
    entry = git(root, "ls-files", "--stage", "--", PLUGIN_PATH)
    match = re.fullmatch(r"160000 ([0-9a-f]{40}) 0\t" + re.escape(PLUGIN_PATH), entry)
    if not match:
        raise ValueError("Conductor must have one resolved gitlink in the index")
    commit = match[1]
    if git(plugin, "rev-parse", "HEAD") != commit:
        raise ValueError(
            "Conductor checkout differs from the indexed gitlink; initialize the recorded pin"
        )
    if git(plugin, "status", "--porcelain=v1", "--untracked-files=all"):
        raise ValueError("Conductor upstream checkout contains unreviewed changes")
    sources = {
        path: sha256(file_bytes(plugin, path))
        for path in git(plugin, "ls-files", "-z").split("\0")
        if path
    }
    adapters = {}
    for name in SKILLS:
        if f"skills/{name}/SKILL.md" not in sources:
            raise ValueError(f"missing upstream skill: {name}")
        adapter = f".agents/skills/{name}/SKILL.md"
        adapters[adapter] = sha256(file_bytes(root, adapter))
    return {"commit": commit, "upstream_files_sha256": sources, "adapters_sha256": adapters}


def adapter_pin(content: str) -> str | None:
    """Read the one upstream pin from the existing, deliberately narrow frontmatter."""
    sections = content.split("---\n", 2)
    if len(sections) != 3 or sections[0]:
        return None
    lines = sections[1].splitlines()
    if lines.count("metadata:") != 1:
        return None
    metadata = []
    for line in lines[lines.index("metadata:") + 1 :]:
        if not line.startswith("  "):
            break
        if line.strip().startswith("upstream_commit:"):
            metadata.append(line)
    if len(metadata) == 1:
        match = re.fullmatch(r'  upstream_commit: "([0-9a-f]{40})"', metadata[0])
        if match:
            return match[1]
    return None


def review_errors(root: Path, lock: dict, actual: dict) -> list[str]:
    binding = lock.get("review")
    if not isinstance(binding, dict) or not isinstance(binding.get("path"), str):
        return ["missing independent reconciliation review binding"]
    try:
        content = file_bytes(root, binding["path"])
        review = read_object(root, binding["path"])
    except (OSError, ValueError) as exc:
        return [f"invalid reconciliation review: {exc}"]
    errors = []
    if sha256(content) != binding.get("sha256"):
        errors.append("reconciliation review bytes differ from the lock")
    reviewer = review.get("reviewer")
    if (
        review.get("schema_version") != 1
        or review.get("decision") != "accepted"
        or review.get("independent") is not True
        or not isinstance(reviewer, dict)
        or reviewer.get("kind") not in ("agent", "human")
        or not isinstance(reviewer.get("identity"), str)
        or not reviewer["identity"].strip()
        or not isinstance(review.get("summary"), str)
        or not review["summary"].strip()
    ):
        errors.append(
            "reconciliation review must identify an independent reviewer and accepted result"
        )
    if review.get("to_commit") != actual["commit"]:
        errors.append("reconciliation review does not cover the current gitlink")
    for field, inventory in (
        ("upstream_snapshot_sha256", "upstream_files_sha256"),
        ("adapter_snapshot_sha256", "adapters_sha256"),
    ):
        if review.get(field) != inventory_sha256(actual[inventory]):
            errors.append(f"reconciliation review has stale {field}")
    return errors


def verify(root: Path) -> list[str]:
    try:
        lock = read_object(root, LOCK_PATH)
        actual = snapshot(root)
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        return [f"cannot inspect Conductor installation: {exc}"]
    errors = []
    expected = lock.get("commit")
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{40}", expected):
        errors.append("invalid lock commit")
    if lock.get("schema_version") != 2:
        errors.append("Conductor lock requires source and adapter provenance (schema_version 2)")
    if lock.get("repository") != UPSTREAM.removesuffix(".git"):
        errors.append("unexpected locked Conductor repository")
    if actual["commit"] != expected:
        errors.append(
            f"gitlink is {actual['commit']}, expected locked commit {expected}; reconciliation required"
        )
    if lock.get("upstream_files_sha256") != actual["upstream_files_sha256"]:
        errors.append("upstream file inventory or bytes differ from the reviewed lock")
    if lock.get("adapters_sha256") != actual["adapters_sha256"]:
        errors.append("local adapter inventory or bytes differ from the reviewed lock")
    for path in actual["adapters_sha256"]:
        try:
            pin = adapter_pin(file_bytes(root, path).decode("utf-8"))
        except (OSError, ValueError) as exc:
            errors.append(f"cannot read local adapter {path}: {exc}")
            continue
        if pin != expected:
            errors.append(f"stale or missing adapter pin in frontmatter: {path}")
    errors.extend(review_errors(root, lock, actual))
    return errors


def proposal(root: Path) -> dict:
    """Report candidate evidence only; never stamp review or rewrite local policies."""
    lock = read_object(root, LOCK_PATH)
    current = lock.get("commit")
    if not isinstance(current, str) or not re.fullmatch(r"[0-9a-f]{40}", current):
        raise ValueError("invalid current Conductor lock commit")
    actual = snapshot(root)
    plugin = root / PLUGIN_PATH
    target = actual["commit"]
    diff = git(
        plugin,
        "diff",
        "--binary",
        "--no-ext-diff",
        "--no-textconv",
        current,
        target,
        "--",
        strip=False,
    )
    changed = git(
        plugin, "diff", "--name-only", "--no-ext-diff", "--no-textconv", current, target, "--"
    )
    return {
        "schema_version": 1,
        "status": "review_required",
        "current_commit": current,
        "candidate_commit": target,
        "changed_upstream_paths": changed.splitlines(),
        "upstream_diff_sha256": sha256(diff.encode("utf-8")),
        "upstream_files_sha256": actual["upstream_files_sha256"],
        "adapters_sha256": actual["adapters_sha256"],
        "instructions": (
            "Review the upstream diff and local adaptations independently, then update "
            "the review receipt and lock together. This proposal is not acceptance."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true", help="verify the reviewed installation (default)"
    )
    mode.add_argument(
        "--proposal",
        action="store_true",
        help="print candidate evidence without modifying or accepting it",
    )
    args = parser.parse_args()
    if args.proposal:
        try:
            print(json.dumps(proposal(ROOT), indent=2, sort_keys=True))
        except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
            print(f"Cannot inspect Conductor proposal: {exc}")
            return 1
        return 0

    errors = verify(ROOT)
    if errors:
        print("Conductor installation errors: " + "; ".join(errors))
        return 1
    print(
        "Conductor gitlink, source bytes, local adapters and independent review are synchronized."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
