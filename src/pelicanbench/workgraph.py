"""Deterministic Conductor-to-GitHub work-graph generation."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, cast

from .timeutil import utc_now_iso

PHASE_NAMES = {
    "P0": "Contract",
    "P1": "Prototype",
    "P2": "Validated",
    "P3": "Hardened",
}


def track_metadata_paths(project: Path) -> list[Path]:
    """Return active and archived Conductor track metadata in stable order."""

    paths = [
        *(project / "conductor/tracks").glob("*/metadata.json"),
        *(project / "conductor/archive").glob("*/metadata.json"),
    ]
    return sorted(paths, key=lambda path: path.parent.name)


def _read_object(path: Path) -> dict[str, Any]:
    value = cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))
    return value


def _track_summary(track_directory: Path) -> str:
    spec = (track_directory / "spec.md").read_text(encoding="utf-8")
    marker = "## Overview\n\n"
    if marker not in spec:
        raise ValueError(f"missing Overview section in {track_directory / 'spec.md'}")
    return spec.split(marker, 1)[1].split("\n\n", 1)[0].strip()


def _existing_numbers(manifest_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    if not manifest_path.exists():
        return {}, {}
    manifest = _read_object(manifest_path)
    tracks = {
        str(item.get("track_id")): item
        for item in cast(list[dict[str, Any]], manifest.get("tracks", []))
    }
    blockers = {
        str(item.get("id")): item
        for item in cast(list[dict[str, Any]], manifest.get("release_blockers", []))
    }
    return tracks, blockers


def _criterion_record(value: object, *, blocker_id: str, index: int) -> dict[str, Any]:
    if isinstance(value, str):
        return {
            "id": f"{blocker_id}-C{index}",
            "text": value,
            "status": "planned",
            "evidence": [],
        }
    if not isinstance(value, dict):
        raise TypeError(f"{blocker_id} closure criterion {index} must be text or an object")
    raw = cast(dict[str, Any], value)
    return {
        "id": str(raw.get("id", f"{blocker_id}-C{index}")),
        "text": str(raw["text"]),
        "status": str(raw.get("status", "planned")),
        "evidence": list(map(str, cast(list[Any], raw.get("evidence", [])))),
    }


def _blocker_body(blocker: dict[str, Any]) -> str:
    criteria = [
        _criterion_record(value, blocker_id=str(blocker["id"]), index=index)
        for index, value in enumerate(blocker.get("closure_criteria", []), 1)
    ]
    checklist = "\n".join(
        f"- [{'x' if item['status'] == 'complete' else ' '}] "
        f"**{item['id']}** {item['text']} (`{item['status']}`)"
        for item in criteria
    )
    evidence_lines = "\n".join(f"- `{path}`" for path in blocker.get("evidence", []))
    criterion_evidence: list[str] = []
    for item in criteria:
        for path in cast(list[str], item["evidence"]):
            criterion_evidence.append(f"- **{item['id']}:** `{path}`")
    criterion_section = "\n".join(criterion_evidence) or "- No criterion-specific evidence yet."
    return (
        "## Cross-track release blocker\n\n"
        f"**Blocker:** {blocker['id']} — {blocker['title']}\n"
        f"**State:** `{blocker.get('status', 'planned')}`\n"
        f"**Evidence level:** `{blocker.get('evidence_level', 'E0')}`\n"
        f"**Linked tracks:** {', '.join(map(str, blocker.get('linked_tracks', [])))}\n\n"
        f"{blocker['summary']}\n\n"
        "## Closure criteria\n\n"
        f"{checklist}\n\n"
        "## Current evidence\n\n"
        f"{evidence_lines}\n\n"
        "## Criterion evidence\n\n"
        f"{criterion_section}\n\n"
        "This issue is managed from `conductor/release-blockers.json`.\n"
    )


def _work_package_body(
    package: dict[str, Any],
    *,
    track_id: str,
    track_title: str,
    relative: str,
) -> str:
    status = str(package.get("status", "planned"))
    accepted = status == "complete"
    acceptance = "\n".join(
        f"- [{'x' if accepted else ' '}] {item}"
        for item in map(
            str,
            package.get("acceptance", package.get("acceptance_criteria", [])),
        )
    )
    evidence = "\n".join(f"- `{path}`" for path in package.get("evidence", []))
    blocker = str(package.get("blocker") or "No package-specific blocker declared.")
    predecessor = package.get("transferred_from")
    transfer = ""
    if isinstance(predecessor, dict):
        transfer = (
            f"Transferred from **{predecessor['id']}** "
            f"(original issue #{predecessor['issue_number']}) with unchanged acceptance "
            "criteria, state and evidence level. Engineering archival does not complete "
            "this acceptance package.\n\n"
        )
    return (
        "## Conductor work package\n\n"
        f"**Package:** {package['id']} — {package['title']}\n"
        f"**Track:** {track_id} — {track_title}\n"
        f"**Phase:** {package['phase']}\n"
        f"**State:** `{status}`\n"
        f"**Evidence level:** `{package.get('evidence_level', 'E0')}`\n"
        f"**Plan:** [`{relative}/plan.md`](../blob/main/{relative}/plan.md)\n\n"
        f"{package.get('summary', package.get('description', ''))}\n\n"
        f"{transfer}"
        "## Acceptance criteria\n\n"
        f"{acceptance}\n\n"
        "## Evidence\n\n"
        f"{evidence or '- No repository evidence yet.'}\n\n"
        "## Current constraint\n\n"
        f"{blocker}\n\n"
        "This issue is generated from the authoritative Conductor work-package sources.\n"
    )


def _scope_body(metadata: dict[str, Any]) -> str:
    transfer_record = metadata.get(
        "acceptance_transfer_record", "conductor/acceptance-transfers.json"
    )
    if (
        not isinstance(transfer_record, str)
        or re.fullmatch(r"conductor/acceptance-transfers[-a-z0-9]*\.json", transfer_record) is None
    ):
        raise ValueError(
            "acceptance_transfer_record must match conductor/acceptance-transfers[-a-z0-9]*.json"
        )
    transfer_link = f"[`{Path(transfer_record).name}`](../blob/main/{transfer_record})"
    successor = metadata.get("acceptance_successor")
    if isinstance(successor, dict):
        return (
            "\n### Engineering scope and active acceptance\n\n"
            "This archived track and its completed phases cover the steward-approved "
            "bounded engineering scope only. All original unfinished operational, "
            "scientific and production requirements remain active in "
            f"[{successor['track_id']}](../blob/main/{successor['path']}/plan.md). "
            "No evidence level or release-blocker criterion is promoted by closure. "
            "The full original sources and issue identities are preserved in "
            f"{transfer_link}. "
            "Receipt on main requires the complete harness and protected receiving checks.\n"
        )
    predecessor = metadata.get("engineering_predecessor")
    if isinstance(predecessor, dict):
        return (
            "\n### Inherited engineering and outstanding acceptance\n\n"
            f"[{predecessor['track_id']}](../blob/main/{predecessor['path']}/index.md) "
            "records the approved engineering scope. This active successor preserves "
            "the original requirements, phase states and evidence level. Previously "
            "complete phases reflect inherited engineering evidence; unfinished "
            "operational, scientific and production acceptance remains open, including P3. "
            "The exact original sources and conditional requirements are retained in "
            "this track and bound by "
            f"{transfer_link}.\n"
        )
    return ""


def build_issue_manifest(
    root: str | Path,
    *,
    generated_at: str | None = None,
    preserve_numbers: bool = True,
) -> dict[str, Any]:
    """Build parent, phase, nested work-package and blocker issue records."""

    project = Path(root)
    manifest_path = project / ".github/issues/manifest.json"
    existing_tracks, existing_blockers = (
        _existing_numbers(manifest_path) if preserve_numbers else ({}, {})
    )
    packages_path = project / "conductor/work-packages.json"
    package_source: dict[str, Any] = (
        _read_object(packages_path) if packages_path.exists() else {"packages": []}
    )
    package_records = cast(list[dict[str, Any]], package_source.get("packages", []))
    tracks: list[dict[str, Any]] = []
    package_count = 0
    for metadata_path in track_metadata_paths(project):
        metadata = _read_object(metadata_path)
        track_id = str(metadata["track_id"])
        title = str(metadata["title"])
        directory = metadata_path.parent
        relative = directory.relative_to(project).as_posix()
        previous = existing_tracks.get(track_id, {})
        previous_phases = {
            str(item.get("phase")): item
            for item in cast(list[dict[str, Any]], previous.get("phases", []))
        }
        packages_by_phase: dict[str, list[dict[str, Any]]] = {phase: [] for phase in PHASE_NAMES}
        authoritative_packages = [
            item for item in package_records if str(item.get("track_id")) == track_id
        ]
        if directory.parent.name == "archive":
            if any(state != "complete" for state in metadata["phase_status"].values()):
                raise ValueError(f"archived track {track_id} has an incomplete phase")
            if any(
                item.get("status") != "complete"
                for item in (*metadata.get("work_packages", []), *authoritative_packages)
            ):
                raise ValueError(f"archived track {track_id} has an incomplete work package")
        for package in (
            *cast(list[dict[str, Any]], metadata.get("work_packages", [])),
            *authoritative_packages,
        ):
            phase = str(package["phase"])
            packages_by_phase.setdefault(phase, []).append(package)
        phase_records: list[dict[str, Any]] = []
        for phase in PHASE_NAMES:
            status = str(metadata["phase_status"][phase])
            previous_phase = previous_phases.get(phase, {})
            previous_packages = {
                str(item.get("id")): item for item in previous_phase.get("work_packages", [])
            }
            work_packages: list[dict[str, Any]] = []
            for package in sorted(
                packages_by_phase.get(phase, []), key=lambda item: str(item["id"])
            ):
                package_id = str(package["id"])
                package_status = str(package.get("status", "planned"))
                work_packages.append(
                    {
                        "id": package_id,
                        "phase": phase,
                        "title": f"[{package_id}] {package['title']}",
                        "status": package_status,
                        "evidence_level": str(package.get("evidence_level", "E0")),
                        "body": _work_package_body(
                            package,
                            track_id=track_id,
                            track_title=title,
                            relative=relative,
                        ),
                        "issue_number": previous_packages.get(package_id, {}).get("issue_number"),
                    }
                )
            package_count += len(work_packages)
            body = (
                "## Conductor phase\n\n"
                f"**Track:** {track_id} — {title}\n"
                f"**Phase:** {phase}\n"
                f"**State:** `{status}`\n"
                f"**Evidence level:** `{metadata.get('evidence_level', 'E0')}`\n"
                f"**Plan:** [`{relative}/plan.md`](../blob/main/{relative}/plan.md)\n"
                f"**Nested work packages:** {len(work_packages)}\n\n"
                "### Exit criterion\n\n"
                "Complete the phase tasks and nested work packages with repository evidence, "
                "run `scripts/harness.sh`, update Conductor status, and record "
                "score-compatibility impact.\n"
            )
            body += _scope_body(metadata)
            if metadata.get("blocker") and phase in {"P2", "P3"} and status != "complete":
                body += f"\n### Constraint\n\n{metadata['blocker']}\n"
            phase_records.append(
                {
                    "phase": phase,
                    "title": f"[{track_id}/{phase}] {PHASE_NAMES[phase]}: {title}",
                    "status": status,
                    "body": body,
                    "issue_number": previous_phase.get("issue_number"),
                    "work_packages": work_packages,
                }
            )
        parent_body = (
            "## Conductor track\n\n"
            f"**Track:** {track_id} — {title}\n"
            f"**Specification:** [`{relative}/spec.md`](../blob/main/{relative}/spec.md)\n"
            f"**Plan:** [`{relative}/plan.md`](../blob/main/{relative}/plan.md)\n"
            f"**Evidence level:** `{metadata.get('evidence_level', 'E0')}`\n"
            f"**Nested work packages:** {sum(len(item['work_packages']) for item in phase_records)}\n\n"
            "The parent remains open until P3 is complete. Phase issues are the maturity "
            "graph; their nested work packages are executable, evidence-specific deliverables.\n"
        )
        parent_body += _scope_body(metadata)
        tracks.append(
            {
                "track_id": track_id,
                "title": title,
                "summary": _track_summary(directory),
                "path": relative,
                "evidence_level": str(metadata.get("evidence_level", "E0")),
                "phase_status": metadata["phase_status"],
                "blocker": metadata.get("blocker"),
                "parent_title": f"[{track_id}] {title}",
                "parent_body": parent_body,
                "parent_issue": previous.get("parent_issue"),
                "phases": phase_records,
                **{
                    key: metadata[key]
                    for key in ("acceptance_successor", "engineering_predecessor")
                    if key in metadata
                },
            }
        )

    blockers_value = _read_object(project / "conductor/release-blockers.json")
    blockers: list[dict[str, Any]] = []
    for blocker in blockers_value.get("blockers", []):
        blocker_id = str(blocker["id"])
        previous = existing_blockers.get(blocker_id, {})
        blockers.append(
            {
                "id": blocker_id,
                "title": f"[{blocker_id}] {blocker['title']}",
                "status": str(blocker.get("status", "planned")),
                "evidence_level": str(blocker.get("evidence_level", "E0")),
                "linked_tracks": list(map(str, blocker.get("linked_tracks", []))),
                "body": _blocker_body(blocker),
                "issue_number": previous.get("issue_number"),
            }
        )

    phase_count = sum(len(item["phases"]) for item in tracks)
    return {
        "schema_version": "1.3.0",
        "generated_at": generated_at or utc_now_iso(),
        "repository": "edithatogo/pelican-bench",
        "hierarchy": (
            f"{len(tracks)} parent track issues with {phase_count} native phase sub-issues, "
            f"{package_count} nested work-package issues, plus {len(blockers)} "
            "cross-track release blockers"
        ),
        "tracks": tracks,
        "release_blockers": blockers,
    }
