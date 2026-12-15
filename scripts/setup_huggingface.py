#!/usr/bin/env python3
"""Create and publish PelicanBench Hugging Face dataset and Spaces."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess  # nosec B404
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast

from pelicanbench.hub_publication import (
    SURFACE_SOURCES,
    Surface,
    prepare_hub_snapshot,
    verify_hub_snapshot,
)

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "dataset": ("dataset", "edithatogo/pelican-bench", ROOT / "hf/dataset"),
    "explorer": ("space", "edithatogo/pelican-bench-explorer", ROOT / "hf/space"),
    "openenv": ("space", "edithatogo/pelican-bench-openenv", ROOT / "hf/openenv"),
}
STATIC_FILES = {"README.md", "index.html", "explorer.mjs", "styles.css"}


def validate_publication_targets(targets: list[str]) -> None:
    """Keep unqualified compute deployments outside the public snapshot publisher."""
    if "openenv" in targets:
        raise SystemExit(
            "OpenEnv deployment is held pending image qualification, an eligible "
            "compute account and live endpoint verification. "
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


def publication_source_commit(targets: list[str]) -> str:
    """Bind the published files to their committed, reviewed Git source."""
    sources = sorted(
        {path for target in targets for path in SURFACE_SOURCES[cast(Surface, target)].values()}
    )
    git = shutil.which("git")
    if git is None:
        raise SystemExit("Git is required to bind the publication source.")
    subprocess.run(  # nosec B603
        [git, "ls-files", "--error-unmatch", "--", *sources],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    changed = subprocess.run(  # nosec B603
        [git, "diff", "--name-only", "HEAD", "--", *sources],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if changed:
        raise SystemExit("Commit the selected publication sources before preparing or publishing.")
    return subprocess.run(  # nosec B603
        [git, "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def stage_snapshot(output: Path, name: str, payload: dict[str, bytes]) -> Path:
    folder = output / name
    if folder.exists() and any(folder.iterdir()):
        raise SystemExit(f"Snapshot destination is not empty: {folder}")
    for relative, data in payload.items():
        destination = folder / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    return folder


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument(
        "--prepare-only",
        action="store_true",
        help="Audit and prepare an exact public snapshot without authenticating or uploading.",
    )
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
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/hub-publication")
    args = parser.parse_args()
    selected = list(dict.fromkeys(args.target or TARGETS))
    for name in selected:
        repo_type, repo_id, folder = TARGETS[name]
        state = " (compute deployment qualification pending)" if name == "openenv" else ""
        print(f"{repo_type}: {repo_id} <- {folder.relative_to(ROOT)}{state}")
    if not args.apply and not args.audit_only and not args.prepare_only:
        print(
            "Dry run only. Select --target, then use --apply with an authenticated HF_TOKEN or hf auth login."
        )
        return 0
    validate_publication_targets(selected)
    audit_publication_dependencies()
    if args.audit_only:
        return 0
    source_commit = publication_source_commit(selected)
    prepared = {
        name: prepare_hub_snapshot(ROOT, cast(Surface, name), source_commit) for name in selected
    }
    if args.prepare_only:
        for name, (_, payload) in prepared.items():
            stage_snapshot(args.output, name, payload)
        print("Reviewed snapshots prepared; no authentication or publication attempted.")
        return 0
    try:
        from huggingface_hub import HfApi, hf_hub_download
    except ImportError as exc:
        raise SystemExit("Install the hub extra: uv sync --locked --extra hub") from exc
    api = HfApi()
    identity = api.whoami()
    if identity.get("name") != "edithatogo":
        raise SystemExit("Publication requires the edithatogo account; no repository was changed.")
    print(f"Authenticated as {identity.get('name') or identity.get('fullname')}")
    for name in selected:
        repo_type, repo_id, _ = TARGETS[name]
        snapshot, payload = prepared[name]
        kwargs = {
            "repo_id": repo_id,
            "repo_type": repo_type,
            "exist_ok": True,
            "private": args.private,
        }
        if repo_type == "space":
            kwargs["space_sdk"] = "static"
        api.create_repo(**kwargs)
        info = api.repo_info(repo_id=repo_id, repo_type=repo_type)
        if info.private != args.private:
            raise SystemExit("Existing Hub repository visibility differs; no files uploaded.")
        existing = api.list_repo_files(repo_id=repo_id, repo_type=repo_type, revision=info.sha)
        if set(existing) - set(payload) - {".gitattributes"}:
            raise SystemExit("Hub repository contains unmanaged files; no files uploaded.")
        with TemporaryDirectory(prefix="pelicanbench-hub-snapshot-") as temporary:
            folder = stage_snapshot(Path(temporary), name, payload)
            commit = api.upload_folder(
                repo_id=repo_id,
                repo_type=repo_type,
                folder_path=folder,
                allow_patterns=sorted(payload),
                parent_commit=info.sha,
                commit_message=f"chore: publish reviewed {name} snapshot from {source_commit[:12]}",
            )
            paths = api.list_repo_files(repo_id=repo_id, repo_type=repo_type, revision=commit.oid)
            if set(paths) - {".gitattributes"} != set(payload):
                raise SystemExit("Hub read-back contains missing or unmanaged files.")
            received = {
                path: Path(
                    hf_hub_download(
                        repo_id=repo_id,
                        repo_type=repo_type,
                        filename=path,
                        revision=commit.oid,
                        force_download=True,
                    )
                ).read_bytes()
                for path in paths
                if path != ".gitattributes"
            }
            receipt = verify_hub_snapshot(snapshot, payload, received, commit.oid)
        args.output.mkdir(parents=True, exist_ok=True)
        receipt_path = args.output / f"{name}-{receipt['remote_revision']}-receipt.json"
        receipt_text = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
        if receipt_path.exists():
            if receipt_path.read_text(encoding="utf-8") != receipt_text:
                raise SystemExit(
                    "Retained Hub receipt differs; existing evidence was not overwritten."
                )
        else:
            receipt_path.write_text(receipt_text, encoding="utf-8")
    print("Hugging Face snapshots synchronized and verified at immutable revisions.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
