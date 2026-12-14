#!/usr/bin/env python3
"""Create and publish PelicanBench Hugging Face dataset and Spaces."""

from __future__ import annotations

import argparse
import shutil
import subprocess  # nosec B404
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "dataset": ("dataset", "edithatogo/pelican-bench", ROOT / "hf/dataset"),
    "explorer": ("space", "edithatogo/pelican-bench-explorer", ROOT / "hf/space"),
    "openenv": ("space", "edithatogo/pelican-bench-openenv", ROOT / "hf/openenv"),
}
STATIC_FILES = {"README.md", "index.html", "explorer.mjs", "styles.css"}


def validate_publication_targets(targets: list[str]) -> None:
    """Keep the unimplemented transport and unreviewed Space runtimes ineligible."""
    if "openenv" in targets:
        raise SystemExit(
            "OpenEnv is a transport placeholder, not a qualified Space deployment. "
            "Select --target dataset or --target explorer; publication was not attempted."
        )
    if "explorer" not in targets:
        return
    folder = TARGETS["explorer"][2]
    paths = list(folder.iterdir())
    if {path.name for path in paths} != STATIC_FILES or any(
        not path.is_file() or path.is_symlink() for path in paths
    ):
        raise SystemExit("Static explorer bundle changed; publication was not attempted.")
    readme = (folder / "README.md").read_text(encoding="utf-8").split("---", 2)
    runtime_lines = (
        []
        if len(readme) != 3
        else [
            line
            for line in readme[1].splitlines()
            if line.partition(":")[0].strip()
            in {"sdk", "sdk_version", "app_file", "app_build_command"}
        ]
    )
    if readme[0].strip() or sorted(runtime_lines) != ["app_file: index.html", "sdk: static"]:
        raise SystemExit(
            "Explorer must use the reviewed static SDK; publication was not attempted."
        )


def audit_publication_dependencies() -> None:
    """Audit the actual Hub client closure; the static explorer has no runtime packages."""
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit(
            "Install uv before auditing publishing dependencies; publication was not attempted."
        )
    with TemporaryDirectory(prefix="pelicanbench-hub-audit-") as temporary:
        requirements = str(Path(temporary) / "publishing.txt")
        commands = (
            [
                uv,
                "export",
                "--locked",
                "--no-dev",
                "--extra",
                "hub",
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
                "Publishing dependency audit failed; publication was not attempted."
            ) from exc


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument(
        "--audit-only",
        action="store_true",
        help="Validate selected surfaces and audit their locked client without authenticating.",
    )
    parser.add_argument(
        "--target",
        choices=tuple(TARGETS),
        action="append",
        help="Select a surface; repeat to select more than one. Default previews all surfaces.",
    )
    parser.add_argument("--private", action="store_true")
    args = parser.parse_args()
    selected = list(dict.fromkeys(args.target or TARGETS))
    for name in selected:
        repo_type, repo_id, folder = TARGETS[name]
        state = " (deployment held: transport placeholder)" if name == "openenv" else ""
        print(f"{repo_type}: {repo_id} <- {folder.relative_to(ROOT)}{state}")
    if not args.apply and not args.audit_only:
        print(
            "Dry run only. Select --target, then use --apply with an authenticated HF_TOKEN or hf auth login."
        )
        return 0
    validate_publication_targets(selected)
    audit_publication_dependencies()
    if args.audit_only:
        return 0
    try:
        from huggingface_hub import HfApi
    except ImportError as exc:
        raise SystemExit("Install the hub extra: uv sync --locked --extra hub") from exc
    api = HfApi()
    identity = api.whoami()
    print(f"Authenticated as {identity.get('name') or identity.get('fullname')}")
    for name in selected:
        repo_type, repo_id, folder = TARGETS[name]
        kwargs = {
            "repo_id": repo_id,
            "repo_type": repo_type,
            "exist_ok": True,
            "private": args.private,
        }
        if repo_type == "space":
            kwargs["space_sdk"] = "static"
        api.create_repo(**kwargs)
        api.upload_folder(
            repo_id=repo_id,
            repo_type=repo_type,
            folder_path=folder,
            allow_patterns=sorted(STATIC_FILES) if name == "explorer" else None,
            commit_message="chore: publish PelicanBench scaffold",
        )
    print("Hugging Face repositories synchronized.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
