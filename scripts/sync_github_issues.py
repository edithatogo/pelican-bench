#!/usr/bin/env python3
"""Synchronise the nested Conductor work graph with GitHub using ``gh``.

The script is dry-run by default. Under ``--apply`` it creates or updates work-package
issues, phase issues, track parents and cross-track release blockers. It then attaches
work packages beneath phases and phases beneath tracks through GitHub native sub-issues
where supported. Generated checklists remain authoritative when that endpoint is absent.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess  # nosec B404
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / ".github/issues/manifest.json"
STATE = ROOT / ".github/issue-sync-state.json"
OWNER = "edithatogo"
BASE_LABELS: dict[str, tuple[str, str]] = {
    "conductor": ("5319e7", "Managed by the repository Conductor work graph"),
    "track": ("1d76db", "Top-level Conductor capability track"),
    "phase": ("8250df", "Conductor maturity phase"),
    "work-package": ("c5def5", "Evidence-specific nested Conductor deliverable"),
    "release-blocker": ("b60205", "Cross-track benchmark release blocker"),
    "phase:P0": ("bfdadc", "Contract phase"),
    "phase:P1": ("9be9a8", "Prototype phase"),
    "phase:P2": ("fbca04", "Validated phase"),
    "phase:P3": ("0e8a16", "Hardened phase"),
    "status:complete": ("0e8a16", "Repository exit criteria are currently evidenced"),
    "status:partial": ("fbca04", "Some phase exit criteria are evidenced"),
    "status:blocked": ("b60205", "External dependency or governance constraint blocks completion"),
    "status:planned": ("d4c5f9", "Planned work with no completion claim"),
    "status:reopened": ("d93f0b", "Previously claimed evidence has been reopened"),
    "evidence:E0": ("d4c5f9", "Defined"),
    "evidence:E1": ("c5def5", "Implemented"),
    "evidence:E2": ("fbca04", "Fixture-verified"),
    "evidence:E3": ("9be9a8", "Empirically calibrated"),
    "evidence:E4": ("bfdadc", "Independently reproduced"),
    "evidence:E5": ("0e8a16", "Operationally hardened"),
}


def run_json(command: list[str]) -> Any:
    completed = subprocess.run(  # nosec B603
        command,
        cwd=ROOT,
        text=True,
        check=True,
        stdout=subprocess.PIPE,
    )
    output = completed.stdout.strip()
    return json.loads(output) if output else None


def gh_api(
    endpoint: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
) -> Any:
    command = ["gh", "api", endpoint, "--method", method]
    if payload is not None:
        command.extend(["--input", "-"])
        completed = subprocess.run(  # nosec B603, B607
            command,
            cwd=ROOT,
            text=True,
            check=True,
            input=json.dumps(payload),
            stdout=subprocess.PIPE,
        )
        return json.loads(completed.stdout) if completed.stdout.strip() else None
    return run_json(command)


def find_issue(repo: str, title: str) -> dict[str, Any] | None:
    query = quote(f'repo:{repo} is:issue in:title "{title}"')
    payload = gh_api(f"search/issues?q={query}&per_page=20")
    return next((item for item in payload.get("items", []) if item.get("title") == title), None)


def track_label(track_id: str) -> tuple[str, str, str]:
    colour = hashlib.sha256(track_id.encode("utf-8")).hexdigest()[:6]
    return f"track:{track_id}", colour, f"Conductor track {track_id}"


def ensure_labels(repo: str, tracks: list[dict[str, Any]]) -> None:
    existing = {item["name"]: item for item in gh_api(f"repos/{repo}/labels?per_page=100")}
    desired = dict(BASE_LABELS)
    for track in tracks:
        name, colour, description = track_label(str(track["track_id"]))
        desired[name] = (colour, description)
    for name, (colour, description) in desired.items():
        payload = {"name": name, "color": colour, "description": description}
        if name in existing:
            gh_api(f"repos/{repo}/labels/{quote(name, safe='')}", method="PATCH", payload=payload)
        else:
            gh_api(f"repos/{repo}/labels", method="POST", payload=payload)


def ensure_issue(
    repo: str,
    *,
    title: str,
    body: str,
    status: str = "planned",
    labels: list[str] | None = None,
    issue_number: int | None = None,
) -> dict[str, Any]:
    desired_state = "closed" if status == "complete" else "open"
    mutable_payload: dict[str, Any] = {
        "title": title,
        "body": body,
        "state": desired_state,
        "assignees": [OWNER],
        "labels": labels or [],
    }
    if desired_state == "closed":
        mutable_payload["state_reason"] = "completed"
    existing = (
        gh_api(f"repos/{repo}/issues/{issue_number}")
        if issue_number is not None
        else find_issue(repo, title)
    )
    if existing is None:
        issue = gh_api(
            f"repos/{repo}/issues",
            method="POST",
            payload={
                "title": title,
                "body": body,
                "assignees": [OWNER],
                "labels": labels or [],
            },
        )
        if desired_state == "closed":
            issue = gh_api(
                f"repos/{repo}/issues/{issue['number']}",
                method="PATCH",
                payload={"state": "closed", "state_reason": "completed"},
            )
        return issue
    return gh_api(
        f"repos/{repo}/issues/{existing['number']}",
        method="PATCH",
        payload=mutable_payload,
    )


def attach_native_sub_issue(repo: str, parent_number: int, child_id: int) -> None:
    endpoint = f"repos/{repo}/issues/{parent_number}/sub_issues"
    try:
        existing = gh_api(endpoint)
        if not any(int(item["id"]) == child_id for item in existing):
            gh_api(endpoint, method="POST", payload={"sub_issue_id": child_id})
    except subprocess.CalledProcessError:
        print(
            f"Native sub-issue attachment unavailable for #{parent_number}; "
            "the generated checklist remains authoritative."
        )


def _require_transfer(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"Acceptance transfer: {message}")


def _transfer_object(
    root: Path, relative: str, expected_sha256: str | None = None
) -> dict[str, Any]:
    _require_transfer(isinstance(relative, str), "record path must be a string")
    name = PurePosixPath(relative)
    _require_transfer(
        not name.is_absolute()
        and name.as_posix() == relative
        and name.suffix == ".json"
        and not set(name.parts) & {".", "..", ".git"}
        and "\\" not in relative
        and all(ord(character) >= 32 for character in relative),
        "unsafe record path",
    )
    path = root
    for part in name.parts:
        path /= part
        _require_transfer(not path.is_symlink(), "symlink record path")
    _require_transfer(path.is_file(), "record is not a regular file")
    raw = path.read_bytes()
    if expected_sha256 is not None:
        _require_transfer(
            isinstance(expected_sha256, str)
            and re.fullmatch(r"sha256:[0-9a-f]{64}", expected_sha256) is not None
            and "sha256:" + hashlib.sha256(raw).hexdigest() == expected_sha256,
            "record digest mismatch",
        )

    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            _require_transfer(key not in result, "duplicate JSON field")
            result[key] = value
        return result

    value = json.loads(raw, object_pairs_hook=unique)
    _require_transfer(isinstance(value, dict), "record must be an object")
    return value


def approved_acceptance_reparents(
    root: Path, tracks: list[dict[str, Any]], repo: str
) -> dict[str, dict[str, Any]]:
    """Authorize only explicitly bound new successor package moves, without I/O to GitHub.

    Existing legacy handoffs and ordinary tracks keep their attachment behavior.
    Preview relation fields grant no authority. A declared new authoritative
    relation requires matching registry, proposal and owner-decision file hashes.
    """
    authorized: dict[str, dict[str, Any]] = {}
    for track in tracks:
        if not isinstance(track.get("engineering_predecessor"), dict):
            continue
        metadata = _transfer_object(root, f"{track['path']}/metadata.json")
        record = metadata.get("acceptance_transfer_record", "conductor/acceptance-transfers.json")
        binding = metadata.get("acceptance_transfer_binding")
        if record == "conductor/acceptance-transfers.json" and binding is None:
            continue
        _require_transfer(
            isinstance(record, str)
            and re.fullmatch(r"conductor/acceptance-transfers[-a-z0-9]*\.json", record) is not None
            and isinstance(binding, dict)
            and set(binding) == {"registry_sha256", "proposal_sha256", "decision_sha256"}
            and all(
                isinstance(value, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", value) is not None
                for value in binding.values()
            ),
            "new successor requires an explicit approval binding",
        )
        _require_transfer(
            metadata.get("approved") is True
            and metadata.get("preview_only") is False
            and metadata.get("track_id") == track["track_id"]
            and metadata.get("engineering_predecessor") == track["engineering_predecessor"],
            "successor is unapproved or its declared identity differs",
        )
        registry = _transfer_object(root, record, binding["registry_sha256"])
        _require_transfer(
            registry.get("schema_version") == "pelicanbench.acceptance-transfers.v2"
            and registry.get("repository") == repo
            and registry.get("approved") is True
            and registry.get("preview_only") is False
            and all(
                registry.get(key) is False
                for key in (
                    "requirements_waived",
                    "evidence_levels_promoted",
                    "archive_validator_relaxed",
                )
            ),
            "registry is unapproved or has an incompatible scope",
        )
        _require_transfer(
            registry.get("proposal_sha256") == binding["proposal_sha256"],
            "proposal binding differs",
        )
        proposal = _transfer_object(root, registry["proposal_path"], binding["proposal_sha256"])
        approval = registry.get("approval", {})
        _require_transfer(
            isinstance(approval, dict)
            and approval.get("decision_sha256") == binding["decision_sha256"],
            "decision binding differs",
        )
        decision = _transfer_object(root, approval["decision_path"], binding["decision_sha256"])
        _require_transfer(
            proposal.get("schema_version")
            == "pelicanbench.requested-track-archive-handoff-proposal.v4"
            and proposal.get("repository") == repo
            and proposal.get("approved") is False
            and decision.get("schema_version") == "pelicanbench.acceptance-scope-decision.v1"
            and decision.get("approved") is True
            and decision.get("proposal_sha256") == binding["proposal_sha256"],
            "owner decision does not approve the bound proposal",
        )
        proposed = {row["original_track_id"]: row for row in proposal["tracks"]}
        transfers = {row["original_track_id"]: row for row in registry["transfers"]}
        mapping = {key: row["proposed_successor"]["track_id"] for key, row in proposed.items()}
        _require_transfer(
            len(proposed) == len(proposal["tracks"])
            and len(transfers) == len(registry["transfers"])
            and len(set(mapping.values())) == len(mapping)
            and set(transfers) == set(proposed)
            and {key: row["successor_track_id"] for key, row in transfers.items()} == mapping
            and decision.get("track_map") == mapping,
            "approved track mapping differs",
        )
        predecessor = track["engineering_predecessor"]
        old_id = predecessor["track_id"]
        _require_transfer(old_id in proposed, "predecessor is absent from the approved mapping")
        original, transfer = proposed[old_id], transfers[old_id]
        successor = original["proposed_successor"]
        _require_transfer(
            successor["track_id"] == track["track_id"] == transfer["successor_track_id"]
            and successor["path"] == track["path"] == transfer["successor_path"]
            and original["original_path"].replace("/tracks/", "/archive/", 1)
            == predecessor["path"]
            == transfer["archived_path"]
            and transfer["original_issue_manifest_record"]
            == original["original_issue_manifest_record"]
            and transfer["work_packages"] == original["work_packages"],
            "registry changes original phase or package records",
        )
        old_phases = {
            phase["phase"]: phase for phase in original["original_issue_manifest_record"]["phases"]
        }
        expected_packages = [
            row["proposed_package_id"]
            for row in original["work_packages"]
            if row["original_record"]["status"] != "complete"
        ]
        present_packages = [
            package["id"] for phase in track["phases"] for package in phase.get("work_packages", [])
        ]
        _require_transfer(
            len(expected_packages) == len(set(expected_packages))
            and len(present_packages) == len(set(present_packages))
            and set(expected_packages) == set(present_packages),
            "approved unfinished package inventory differs",
        )
        source_packages = _transfer_object(root, "conductor/work-packages.json").get("packages", [])
        source_packages = [*source_packages, *metadata.get("work_packages", [])]
        for phase in track["phases"]:
            for package in phase.get("work_packages", []):
                matches = [
                    row
                    for row in original["work_packages"]
                    if row["proposed_package_id"] == package["id"]
                ]
                _require_transfer(
                    len(matches) == 1, "package is absent or duplicated in approved records"
                )
                row = matches[0]
                old = row["original_record"]
                expected = dict(old, id=track["track_id"] + old["id"][len(old_id) :])
                if "track_id" in expected:
                    expected["track_id"] = track["track_id"]
                current = [item for item in source_packages if item["id"] == package["id"]]
                old_phase = old_phases.get(phase["phase"], {})
                old_issues = [
                    item for item in old_phase.get("work_packages", []) if item["id"] == old["id"]
                ]
                _require_transfer(
                    old["id"].startswith(f"{old_id}-{phase['phase']}-")
                    and old["status"] != "complete"
                    and row["proposed_authoritative_record"] == expected
                    and row["proposed_owner_track_id"] == track["track_id"]
                    and current == [expected]
                    and package["id"] == expected["id"]
                    and package["phase"] == old["phase"] == phase["phase"]
                    and package["status"] == old["status"]
                    and package["evidence_level"] == old["evidence_level"]
                    and type(row["github_issue_number"]) is int
                    and row["github_issue_number"] > 0
                    and row["github_issue_number"] == package["issue_number"]
                    and len(old_issues) == 1
                    and old_issues[0]["issue_number"] == package["issue_number"]
                    and type(old_phase.get("issue_number")) is int
                    and old_phase["issue_number"] > 0
                    and package["id"] not in authorized,
                    "package fields, issue identity or predecessor phase differ",
                )
                _require_transfer(
                    package["issue_number"]
                    not in {item["issue_number"] for item in authorized.values()},
                    "package issue identity is duplicated",
                )
                authorized[package["id"]] = {
                    "package_id": package["id"],
                    "issue_number": package["issue_number"],
                    "old_parent_number": old_phase["issue_number"],
                    "phase": phase["phase"],
                    "source_track_id": old_id,
                    "successor_track_id": track["track_id"],
                    **binding,
                }
    return authorized


def attach_approved_acceptance_sub_issue(
    repo: str,
    parent: dict[str, Any],
    child: dict[str, Any],
    authorization: dict[str, Any],
) -> None:
    """Move one approved existing package and verify identity and actual parent.

    These calls deliberately do not use the ordinary optional-API fallback.
    Unknown parentage, unavailable reads and failed post-write verification fail.
    """
    number = authorization["issue_number"]
    _require_transfer(
        child.get("number") == number
        and type(child.get("id")) is int
        and child["id"] > 0
        and type(parent.get("number")) is int
        and parent["number"] > 0
        and parent["number"] != authorization["old_parent_number"]
        and type(parent.get("id")) is int
        and parent["id"] > 0,
        "child or target parent identity differs",
    )
    child_endpoint = f"repos/{repo}/issues/{number}"

    def verify_child() -> None:
        actual = gh_api(child_endpoint)
        _require_transfer(
            isinstance(actual, dict)
            and actual.get("number") == number
            and actual.get("id") == child["id"],
            "child issue identity readback differs",
        )

    def same_issue(actual: Any, expected: dict[str, Any]) -> bool:
        return (
            isinstance(actual, dict)
            and actual.get("number") == expected["number"]
            and actual.get("id") == expected["id"]
        )

    _require_transfer(
        same_issue(gh_api(f"repos/{repo}/issues/{parent['number']}"), parent),
        "target parent identity is unverifiable",
    )
    verify_child()
    current_parent = gh_api(child_endpoint + "/parent")
    if same_issue(current_parent, parent):
        return
    old_number = authorization["old_parent_number"]
    _require_transfer(
        isinstance(current_parent, dict) and current_parent.get("number") == old_number,
        "current parent is not the registered predecessor phase",
    )
    old_parent = gh_api(f"repos/{repo}/issues/{old_number}")
    _require_transfer(
        isinstance(old_parent, dict)
        and old_parent.get("number") == old_number
        and type(old_parent.get("id")) is int
        and old_parent["id"] > 0
        and same_issue(current_parent, old_parent),
        "predecessor parent identity is unverifiable",
    )
    attached = gh_api(
        f"repos/{repo}/issues/{parent['number']}/sub_issues",
        method="POST",
        payload={"sub_issue_id": child["id"], "replace_parent": True},
    )
    _require_transfer(same_issue(attached, child), "replacement returned a different child")
    verify_child()
    _require_transfer(
        same_issue(gh_api(child_endpoint + "/parent"), parent),
        "new parent readback differs",
    )


def parent_status(phases: list[dict[str, Any]]) -> str:
    values = {str(phase.get("status", "planned")) for phase in phases}
    if values == {"complete"}:
        return "complete"
    if "blocked" in values:
        return "blocked"
    if values & {"complete", "partial", "reopened"}:
        return "partial"
    return "planned"


def _package_count(tracks: list[dict[str, Any]]) -> int:
    return sum(
        len(phase.get("work_packages", [])) for track in tracks for phase in track.get("phases", [])
    )


def _checklist(items: list[tuple[dict[str, Any], dict[str, Any]]]) -> str:
    return (
        "\n".join(
            f"- [{'x' if record.get('status') == 'complete' else ' '}] "
            f"#{issue['number']} — `{record.get('status', 'planned')}`"
            for record, issue in items
        )
        or "- No nested work packages are defined for this phase."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default="edithatogo/pelican-bench")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    tracks = manifest["tracks"]
    release_blockers = manifest.get("release_blockers", [])
    package_count = _package_count(tracks)
    phase_count = sum(len(track["phases"]) for track in tracks)
    summary = {
        "repository": args.repo,
        "mode": "apply" if args.apply else "dry-run",
        "parent_issues": len(tracks),
        "phase_issues": phase_count,
        "work_package_issues": package_count,
        "release_blocker_issues": len(release_blockers),
        "total_issues": len(tracks) + phase_count + package_count + len(release_blockers),
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    if not args.apply:
        if not args.summary_only:
            for track in tracks:
                print(track["parent_title"])
                for phase in track["phases"]:
                    print(f"  {phase['title']}")
                    for package in phase.get("work_packages", []):
                        print(f"    {package['title']}")
            for blocker in release_blockers:
                print(blocker["title"])
        return 0
    if shutil.which("gh") is None:
        raise SystemExit("gh CLI is required for --apply")
    reparents = approved_acceptance_reparents(ROOT, tracks, args.repo)
    run_json(["gh", "auth", "status", "--json", "hosts"])
    ensure_labels(args.repo, tracks)
    state: dict[str, Any] = {"repository": args.repo, "tracks": {}, "release_blockers": {}}
    for track in tracks:
        track_id = str(track["track_id"])
        phase_records: list[dict[str, Any]] = []
        phase_state: dict[str, Any] = {}
        for phase in track["phases"]:
            package_pairs: list[tuple[dict[str, Any], dict[str, Any]]] = []
            for package in phase.get("work_packages", []):
                package_status = str(package.get("status", "planned"))
                package_issue = ensure_issue(
                    args.repo,
                    title=package["title"],
                    body=package["body"],
                    status=package_status,
                    issue_number=package.get("issue_number"),
                    labels=[
                        "conductor",
                        "work-package",
                        f"track:{track_id}",
                        f"phase:{phase['phase']}",
                        f"status:{package_status}",
                        f"evidence:{package.get('evidence_level', 'E0')}",
                    ],
                )
                package["issue_number"] = int(package_issue["number"])
                package_pairs.append((package, package_issue))
            status = str(phase.get("status", "planned"))
            phase_body = (
                phase["body"] + "\n\n## Nested work packages\n\n" + _checklist(package_pairs) + "\n"
            )
            phase_issue = ensure_issue(
                args.repo,
                title=phase["title"],
                body=phase_body,
                status=status,
                issue_number=phase.get("issue_number"),
                labels=[
                    "conductor",
                    "phase",
                    f"track:{track_id}",
                    f"phase:{phase['phase']}",
                    f"status:{status}",
                ],
            )
            phase["issue_number"] = int(phase_issue["number"])
            for package, package_issue in package_pairs:
                authorization = reparents.get(str(package["id"]))
                if authorization is not None:
                    attach_approved_acceptance_sub_issue(
                        args.repo, phase_issue, package_issue, authorization
                    )
                else:
                    attach_native_sub_issue(
                        args.repo,
                        int(phase_issue["number"]),
                        int(package_issue["id"]),
                    )
            phase_records.append(phase_issue)
            phase_state[phase["phase"]] = {
                "issue": int(phase_issue["number"]),
                "work_packages": {
                    package["id"]: int(package["issue_number"]) for package, _ in package_pairs
                },
            }
        checklist = "\n".join(
            f"- [{'x' if phase.get('status') == 'complete' else ' '}] #{issue['number']}"
            for phase, issue in zip(track["phases"], phase_records, strict=True)
        )
        status_summary = "\n".join(
            f"- **{phase['phase']}:** `{phase.get('status', 'planned')}`"
            for phase in track["phases"]
        )
        parent_body = (
            track["parent_body"]
            + "\n\n## Current maturity\n\n"
            + status_summary
            + "\n\n## Phase issues\n\n"
            + checklist
            + "\n"
        )
        current_parent_status = parent_status(track["phases"])
        parent = ensure_issue(
            args.repo,
            title=track["parent_title"],
            body=parent_body,
            status="complete" if current_parent_status == "complete" else "planned",
            issue_number=track.get("parent_issue"),
            labels=[
                "conductor",
                "track",
                f"track:{track_id}",
                f"status:{current_parent_status}",
            ],
        )
        track["parent_issue"] = int(parent["number"])
        for phase_issue in phase_records:
            attach_native_sub_issue(
                args.repo,
                int(parent["number"]),
                int(phase_issue["id"]),
            )
        state["tracks"][track_id] = {
            "parent": int(parent["number"]),
            "phases": phase_state,
        }
    for blocker in release_blockers:
        status = str(blocker.get("status", "planned"))
        issue = ensure_issue(
            args.repo,
            title=blocker["title"],
            body=blocker["body"],
            status=status,
            issue_number=blocker.get("issue_number"),
            labels=[
                "conductor",
                "release-blocker",
                f"status:{status}",
                f"evidence:{blocker.get('evidence_level', 'E0')}",
                *(f"track:{track}" for track in blocker.get("linked_tracks", [])),
            ],
        )
        blocker["issue_number"] = int(issue["number"])
        state["release_blockers"][blocker["id"]] = int(issue["number"])
    MANIFEST.write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    STATE.write_text(json.dumps(state, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(f"Synchronized {summary['total_issues']} issues.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
