#!/usr/bin/env python3
"""Stage a review-only manuscript in the pinned central publication provider."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess  # nosec B404
from pathlib import Path

PROVIDER_COMMIT = "18cb345a12664b9564e7c86f9b6e08ab31f8c234"


def prepare(bundle: Path, provider: Path) -> None:
    """Replace template examples only after verifying the separate provider checkout."""
    project = Path(__file__).resolve().parents[1]
    provider = provider.resolve()
    if provider == project or project.is_relative_to(provider):
        raise ValueError("publication preparation requires a separate provider checkout")
    observed = subprocess.check_output(  # nosec B603 B607
        ["git", "-C", str(provider), "rev-parse", "HEAD"], text=True
    ).strip()
    if observed != PROVIDER_COMMIT:
        raise ValueError("publication provider revision does not match the reviewed pin")
    dirty = subprocess.check_output(  # nosec B603 B607
        ["git", "-C", str(provider), "status", "--porcelain", "--untracked-files=all"],
        text=True,
    )
    if dirty.strip():
        raise ValueError("publication provider checkout must have no modified or untracked files")
    source = bundle / "arxiv/paper"
    metadata = json.loads((source / "metadata.json").read_text())
    if metadata["submission_status"] != "not-submitted":
        raise ValueError("only non-submitted manuscript preparation is supported")
    if not isinstance(metadata.get("abstract"), str) or not metadata["abstract"].strip():
        raise ValueError("the authored manuscript abstract is required before preparation")
    destination = provider / "publishing/arxiv/paper"
    preserved = {"latexmkrc", "readiness-manifest.json"}
    if not all((destination / name).is_file() for name in preserved):
        raise ValueError("provider build configuration or human-gate manifest is missing")
    for path in destination.iterdir():
        if path.name in preserved:
            continue
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()
    for name in ("main.tex", "references.bib"):
        shutil.copyfile(source / name, destination / name)
    # Native figure sources are manuscript inputs, not template examples.
    if (source / "figures").is_dir():
        shutil.copytree(source / "figures", destination / "figures")
    shutil.copyfile(source / "metadata.json", destination / "pelicanbench-metadata-provenance.json")
    mapped = {
        "title": metadata["title"],
        "authors": metadata["authors"],
        "abstract": metadata["abstract"],
        "categories": [metadata["primary_category"], *metadata["secondary_categories"]],
        "license": metadata["license_decision"],
        "comments": "Review preparation only. Authorship, category and license decisions remain open.",
    }
    (destination / "metadata.json").write_text(json.dumps(mapped, indent=2) + "\n")
    shutil.copytree(bundle / ".sourceright", destination / ".sourceright")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--provider", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.bundle, args.provider)
    print("Pinned provider staged for non-submitting preparation; human gates remain open.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
