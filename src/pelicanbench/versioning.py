"""Installed software identity and generated release citation metadata.

The distribution metadata is produced by Hatch's Git version source. These
helpers do not assign versions to benchmark protocols, scorers or data sets.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from importlib.metadata import version as distribution_version
from pathlib import Path
from typing import cast


def project_version(project: Mapping[str, object]) -> str:
    """Read static fixture metadata or the installed dynamic distribution version."""
    if "version" in project:
        return str(project["version"])
    dynamic = project.get("dynamic", ())
    if not isinstance(dynamic, (list, tuple)) or "version" not in dynamic:
        raise ValueError("project does not declare a version authority")
    return distribution_version(str(project["name"]))


def canonical_release_version(value: str) -> str:
    """Normalize a supported stable/alpha/beta/RC release, rejecting development builds."""
    number = r"(?:0|[1-9][0-9]*)"
    match = re.fullmatch(
        rf"({number}\.{number}\.{number})(?:(a|b|rc)({number})|-(alpha|beta|rc)\.({number}))?",
        value,
    )
    if match is None:
        raise ValueError("release requires a stable, alpha, beta or release-candidate version")
    core, short, short_number, long, long_number = match.groups()
    phase = short or {"alpha": "a", "beta": "b", "rc": "rc"}.get(long)
    return core if phase is None else f"{core}{phase}{short_number or long_number}"


def release_metadata(root: Path, version: str) -> dict[str, dict[str, object]]:
    """Render citation templates for one canonical, non-development Python version."""
    if canonical_release_version(version) != version:
        raise ValueError("release metadata requires a canonical Python release version")
    result: dict[str, dict[str, object]] = {}
    for name in ("CITATION.cff", "codemeta.json"):
        document = json.loads((root / name).read_text(encoding="utf-8"))
        if not isinstance(document, dict) or "version" in document:
            raise ValueError("repository citation metadata must be a version-free object")
        result[name] = cast("dict[str, object]", document) | {"version": version}
    return result
