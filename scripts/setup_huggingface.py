#!/usr/bin/env python3
"""Create and publish PelicanBench Hugging Face dataset and Spaces."""

from __future__ import annotations

import argparse
import shutil
import subprocess  # nosec B404
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
TARGETS = (
    ("dataset", "edithatogo/pelican-bench", ROOT / "hf/dataset"),
    ("space", "edithatogo/pelican-bench-explorer", ROOT / "hf/space"),
    ("space", "edithatogo/pelican-bench-openenv", ROOT / "hf/openenv"),
)


def audit_space_dependencies() -> None:
    """Fail closed before authentication if the locked Space closure is not qualified."""
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit(
            "Install uv before auditing Space dependencies; publication was not attempted."
        )
    with TemporaryDirectory(prefix="pelicanbench-hub-audit-") as temporary:
        requirements = str(Path(temporary) / "explorer.txt")
        commands = (
            [
                uv,
                "export",
                "--locked",
                "--no-dev",
                "--extra",
                "explorer",
                "--no-emit-project",
                "--quiet",
                "--format",
                "requirements.txt",
                "--output-file",
                requirements,
            ],
            [
                uv,
                "tool",
                "run",
                "--from",
                "pip-audit==2.10.1",
                "pip-audit",
                "--strict",
                "--no-deps",
                "--disable-pip",
                "--require-hashes",
                "--requirement",
                requirements,
            ],
        )
        try:
            for command in commands:
                # Fixed audit commands, resolved executable, and a private temporary output path.
                subprocess.run(command, cwd=ROOT, check=True)  # nosec B603
        except (OSError, subprocess.CalledProcessError) as exc:
            raise SystemExit(
                "Space dependency audit failed; publication was not attempted."
            ) from exc


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument(
        "--audit-only",
        action="store_true",
        help="Audit locked Space dependencies without authenticating or publishing.",
    )
    parser.add_argument("--private", action="store_true")
    args = parser.parse_args()
    if args.audit_only:
        audit_space_dependencies()
        return 0
    for repo_type, repo_id, folder in TARGETS:
        print(f"{repo_type}: {repo_id} <- {folder.relative_to(ROOT)}")
    if not args.apply:
        print("Dry run only. Use --apply with an authenticated HF_TOKEN or hf auth login.")
        return 0
    audit_space_dependencies()
    try:
        from huggingface_hub import HfApi
    except ImportError as exc:
        raise SystemExit("Install the hub extra: uv sync --locked --extra hub") from exc
    api = HfApi()
    identity = api.whoami()
    print(f"Authenticated as {identity.get('name') or identity.get('fullname')}")
    for repo_type, repo_id, folder in TARGETS:
        kwargs = {
            "repo_id": repo_id,
            "repo_type": repo_type,
            "exist_ok": True,
            "private": args.private,
        }
        if repo_type == "space":
            kwargs["space_sdk"] = "gradio"
        api.create_repo(**kwargs)
        api.upload_folder(
            repo_id=repo_id,
            repo_type=repo_type,
            folder_path=folder,
            commit_message="chore: publish PelicanBench scaffold",
        )
    print("Hugging Face repositories synchronized.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
