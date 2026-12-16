#!/usr/bin/env python3
"""Generate an SPDX 2.3 tracked-source and universal Python lock inventory."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat

# Git is used only for the fixed, read-only tracked-file query below.
import subprocess  # nosec B404
import tomllib
from collections import Counter
from operator import itemgetter
from pathlib import Path
from typing import Any

from pelicanbench.io import content_hash
from pelicanbench.timeutil import utc_now_iso
from pelicanbench.versioning import project_version

ROOT = Path(__file__).resolve().parents[1]
NAME_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


def _normalise_name(value: str) -> str:
    return re.sub(r"[-_.]+", "-", value).lower()


def _spdx_token(value: str) -> str:
    token = re.sub(r"[^A-Za-z0-9.-]+", "-", value).strip("-.")
    return token or "unnamed"


def _direct_dependencies(pyproject: dict[str, Any]) -> set[str]:
    project = pyproject.get("project", {})
    values = list(project.get("dependencies", []))
    for group in project.get("optional-dependencies", {}).values():
        values.extend(group)
    names: set[str] = set()
    for requirement in map(str, values):
        match = NAME_RE.match(requirement)
        if match:
            names.add(_normalise_name(match.group(1)))
    return names


def _source_bytes(relative: str) -> tuple[bytes, bool]:
    """Read working-tree bytes without following file or ancestor symlinks."""
    parts = Path(relative).parts
    if not parts or Path(relative).is_absolute() or ".." in parts:
        raise ValueError(f"invalid tracked path: {relative}")
    directory = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = child
        mode = os.stat(parts[-1], dir_fd=directory, follow_symlinks=False).st_mode
        if stat.S_ISLNK(mode):
            return os.fsencode(os.readlink(parts[-1], dir_fd=directory)), True
        if not stat.S_ISREG(mode):
            raise ValueError(f"tracked source is not a regular file or symlink: {relative}")
        descriptor = os.open(
            parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory
        )
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError(f"tracked source changed file type: {relative}")
            return stream.read(), False
    finally:
        os.close(directory)


def _locked_dependencies(lock: dict[str, Any], project_name: str) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for package in lock["package"]:
        name = _normalise_name(package["name"])
        source = package["source"]
        if name == _normalise_name(project_name) and source in (
            {"editable": "."},
            {"virtual": "."},
        ):
            continue
        candidates.append(
            {
                "name": name,
                "version": str(package["version"]),
                "source": source,
                "resolution-markers": package.get("resolution-markers", []),
            }
        )
    return sorted(candidates, key=lambda item: json.dumps(item, sort_keys=True))


def _source_files() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    # The trusted toolchain supplies git; fixed argv is passed without a shell.
    tracked = subprocess.run(  # nosec B603, B607
        ["git", "ls-files", "--stage", "--recurse-submodules", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout
    for entry in sorted(tracked.split(b"\0")):
        if not entry:
            continue
        metadata, raw_path = entry.split(b"\t", 1)
        mode, _, stage = metadata.split()
        if stage != b"0":
            raise ValueError("cannot inventory an unmerged Git index")
        if mode == b"160000":
            continue  # Only initialized submodules supply individual source files.
        relative = os.fsdecode(raw_path)
        payload, is_link = _source_bytes(relative)
        record = {
            "SPDXID": "SPDXRef-File-" + hashlib.sha256(raw_path).hexdigest(),
            "fileName": relative,
            "checksums": [
                {"algorithm": "SHA256", "checksumValue": hashlib.sha256(payload).hexdigest()},
                {
                    "algorithm": "SHA1",
                    "checksumValue": hashlib.sha1(payload, usedforsecurity=False).hexdigest(),
                },
            ],
            "licenseConcluded": "NOASSERTION",
            "licenseInfoInFiles": ["NOASSERTION"],
            "copyrightText": "NOASSERTION",
        }
        if is_link:
            record["comment"] = "Symlink checksum covers link text; the target was not read."
        records.append(record)
    return sorted(records, key=itemgetter("fileName"))


def build_sbom() -> dict[str, Any]:
    pyproject = tomllib.loads(_source_bytes("pyproject.toml")[0].decode("utf-8"))
    project = pyproject["project"]
    software_version = project_version(project)
    root_id = "SPDXRef-Package-pelicanbench"
    lock_bytes, _ = _source_bytes("uv.lock")
    candidates = _locked_dependencies(tomllib.loads(lock_bytes.decode("utf-8")), project["name"])
    direct = _direct_dependencies(pyproject)
    files = _source_files()
    verification = "".join(sorted(item["checksums"][1]["checksumValue"] for item in files)).encode(
        "ascii"
    )

    packages: list[dict[str, Any]] = [
        {
            "name": str(project["name"]),
            "SPDXID": root_id,
            "versionInfo": software_version,
            "downloadLocation": "https://github.com/edithatogo/pelican-bench",
            "filesAnalyzed": True,
            "packageVerificationCode": {
                "packageVerificationCodeValue": hashlib.sha1(
                    verification, usedforsecurity=False
                ).hexdigest()
            },
            "licenseConcluded": "Apache-2.0",
            "licenseDeclared": "Apache-2.0",
            "primaryPackagePurpose": "APPLICATION",
            "checksums": [],
            "externalRefs": [
                {
                    "referenceCategory": "PACKAGE-MANAGER",
                    "referenceType": "purl",
                    "referenceLocator": f"pkg:pypi/{project['name']}@{software_version}",
                }
            ],
        }
    ]
    dependency_ids: dict[str, list[str]] = {}
    counts = Counter(item["name"] for item in candidates)
    used_ids = {root_id}
    for candidate in candidates:
        name, version = candidate["name"], candidate["version"]
        spdx_id = "SPDXRef-Package-" + _spdx_token(name)
        if counts[name] > 1 or spdx_id == root_id:
            spdx_id += "--" + content_hash(candidate).split(":", 1)[1]
        if spdx_id in used_ids:
            raise ValueError(f"duplicate locked package identity: {name} {version}")
        used_ids.add(spdx_id)
        dependency_ids.setdefault(name, []).append(spdx_id)
        packages.append(
            {
                "name": name,
                "SPDXID": spdx_id,
                "versionInfo": version,
                "downloadLocation": "NOASSERTION",
                "filesAnalyzed": False,
                "licenseConcluded": "NOASSERTION",
                "licenseDeclared": "NOASSERTION",
                "primaryPackagePurpose": "LIBRARY",
                "comment": "Universal uv.lock candidate: " + json.dumps(candidate, sort_keys=True),
                "externalRefs": [
                    {
                        "referenceCategory": "PACKAGE-MANAGER",
                        "referenceType": "purl",
                        "referenceLocator": f"pkg:pypi/{name}@{version}",
                    }
                ]
                if candidate["source"].get("registry") == "https://pypi.org/simple"
                else [],
            }
        )

    relationships: list[dict[str, str]] = [
        {
            "spdxElementId": "SPDXRef-DOCUMENT",
            "relationshipType": "DESCRIBES",
            "relatedSpdxElement": root_id,
        }
    ]
    for file_record in files:
        relationships.append(
            {
                "spdxElementId": root_id,
                "relationshipType": "CONTAINS",
                "relatedSpdxElement": str(file_record["SPDXID"]),
            }
        )
    for name in sorted(direct):
        for dependency_id in dependency_ids.get(name, []):
            relationships.append(
                {
                    "spdxElementId": root_id,
                    "relationshipType": "DEPENDS_ON",
                    "relatedSpdxElement": dependency_id,
                    "comment": "Candidate direct dependency across declared extras and platforms.",
                }
            )

    return {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": "pelican-bench-tracked-source-and-universal-python-lock",
        "documentNamespace": (
            "https://github.com/edithatogo/pelican-bench/sbom/"
            + os.getenv("GITHUB_SHA", "working-tree")
        ),
        "creationInfo": {
            "created": utc_now_iso(),
            "creators": [f"Tool: pelicanbench-generate-sbom/{software_version}"],
            "comment": (
                "Python candidates describe the reviewed universal uv.lock across all extras "
                "and platform markers; this is not an installed-runtime attestation or an "
                "inventory of non-Python dependencies. Files cover Git-tracked working-tree "
                "sources, including initialized submodules; symlinks cover link text only. "
                "uv.lock SHA256: " + hashlib.sha256(lock_bytes).hexdigest()
            ),
        },
        "documentDescribes": [root_id],
        "packages": packages,
        "files": files,
        "relationships": relationships,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(build_sbom(), sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
