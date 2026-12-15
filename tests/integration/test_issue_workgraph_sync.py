from __future__ import annotations

import copy
import hashlib
import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

from pelicanbench.workgraph import build_issue_manifest

pytestmark = pytest.mark.integration


@pytest.fixture
def approved_handoff(root: Path, tmp_path: Path) -> dict:
    """Synthetic approval files only; no live approval or GitHub operation."""
    namespace = runpy.run_path(str(root / "scripts/sync_github_issues.py"))
    repo = "fixture/pelican-bench"
    original = {
        "id": "T07-P2-W03",
        "track_id": "T07",
        "phase": "P2",
        "title": "Synthetic acceptance",
        "status": "partial",
        "evidence_level": "E2",
        "acceptance_criteria": ["Retain the actual requirement."],
    }
    successor = dict(original, id="T29-P2-W03", track_id="T29")
    old_path = "conductor/tracks/t07-fixture"
    new_path = "conductor/tracks/t29-fixture"
    predecessor = {"track_id": "T07", "path": "conductor/archive/t07-fixture"}
    package = {
        "original_id": original["id"],
        "original_record": original,
        "proposed_package_id": successor["id"],
        "proposed_authoritative_record": copy.deepcopy(successor),
        "proposed_owner_track_id": "T29",
        "github_issue_number": 50,
    }
    row = {
        "original_track_id": "T07",
        "original_path": old_path,
        "proposed_successor": {"track_id": "T29", "path": new_path},
        "original_issue_manifest_record": {
            "track_id": "T07",
            "phases": [
                {
                    "phase": "P2",
                    "issue_number": 51,
                    "work_packages": [{"id": original["id"], "issue_number": 50}],
                }
            ],
        },
        "work_packages": [package],
    }
    proposal = {
        "schema_version": "pelicanbench.requested-track-archive-handoff-proposal.v4",
        "repository": repo,
        "approved": False,
        "tracks": [row],
    }
    proposal_path = "benchmark/evidence/synthetic/approval-proposal.json"
    decision_path = "benchmark/evidence/synthetic/owner-decision.json"
    registry_path = "conductor/acceptance-transfers-synthetic.json"
    decision = {
        "schema_version": "pelicanbench.acceptance-scope-decision.v1",
        "approved": True,
        "proposal_sha256": "",
        "track_map": {"T07": "T29"},
    }
    transfer = dict(
        copy.deepcopy(row),
        archived_path=predecessor["path"],
        successor_path=new_path,
        successor_track_id="T29",
    )
    registry = {
        "schema_version": "pelicanbench.acceptance-transfers.v2",
        "repository": repo,
        "approved": True,
        "preview_only": False,
        "requirements_waived": False,
        "evidence_levels_promoted": False,
        "archive_validator_relaxed": False,
        "proposal_path": proposal_path,
        "proposal_sha256": "",
        "approval": {"decision_path": decision_path, "decision_sha256": ""},
        "transfers": [transfer],
    }
    metadata = {
        "track_id": "T29",
        "approved": True,
        "preview_only": False,
        "engineering_predecessor": predecessor,
        "acceptance_transfer_record": registry_path,
        "acceptance_transfer_binding": {},
    }
    track = {
        "track_id": "T29",
        "path": new_path,
        "engineering_predecessor": predecessor,
        "phases": [
            {
                "phase": "P2",
                "work_packages": [
                    {
                        "id": successor["id"],
                        "phase": "P2",
                        "status": "partial",
                        "evidence_level": "E2",
                        "issue_number": 50,
                    }
                ],
            }
        ],
    }

    def write(relative: str, value: dict) -> str:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = (json.dumps(value, sort_keys=True) + "\n").encode()
        path.write_bytes(raw)
        return "sha256:" + hashlib.sha256(raw).hexdigest()

    def refresh() -> None:
        proposal_hash = write(proposal_path, proposal)
        decision["proposal_sha256"] = proposal_hash
        decision_hash = write(decision_path, decision)
        registry["proposal_sha256"] = proposal_hash
        registry["approval"]["decision_sha256"] = decision_hash
        registry_hash = write(registry_path, registry)
        metadata["acceptance_transfer_binding"] = {
            "registry_sha256": registry_hash,
            "proposal_sha256": proposal_hash,
            "decision_sha256": decision_hash,
        }
        write(new_path + "/metadata.json", metadata)
        write("conductor/work-packages.json", {"packages": [successor]})

    refresh()
    return locals()


def _authorization(fixture: dict) -> dict:
    return fixture["namespace"]["approved_acceptance_reparents"](
        fixture["tmp_path"], [fixture["track"]], fixture["repo"]
    )["T29-P2-W03"]


def _fake_reparent_api(fixture: dict, *, parent: int = 51, after: int = 301) -> tuple:
    child = {"number": 50, "id": 50050}
    target = {"number": 301, "id": 50301}
    calls = []
    state = {"parent": parent}

    def api(endpoint: str, *, method: str = "GET", payload: dict | None = None):
        calls.append((endpoint, method, payload))
        if method == "POST":
            state["parent"] = after
            return dict(child)
        if endpoint.endswith("/50/parent"):
            return {"number": state["parent"], "id": 50000 + state["parent"]}
        if endpoint.endswith("/50"):
            return dict(child)
        if endpoint.endswith("/51"):
            return {"number": 51, "id": 50051}
        if endpoint.endswith("/301"):
            return dict(target)
        raise AssertionError(endpoint)

    function = fixture["namespace"]["attach_approved_acceptance_sub_issue"]
    function.__globals__["gh_api"] = api
    return function, child, target, calls


def test_approved_handoff_moves_only_the_same_issue_from_registered_parent(approved_handoff):
    authorization = _authorization(approved_handoff)
    function, child, target, calls = _fake_reparent_api(approved_handoff)
    function(approved_handoff["repo"], target, child, authorization)
    posts = [c for c in calls if c[1] == "POST"]
    assert posts == [
        (
            f"repos/{approved_handoff['repo']}/issues/301/sub_issues",
            "POST",
            {"sub_issue_id": 50050, "replace_parent": True},
        )
    ]
    assert sum(c[0].endswith("/50/parent") for c in calls) == 2
    assert sum(c[0].endswith("/50") for c in calls) == 2


def test_approved_handoff_is_idempotent_when_parent_is_already_correct(approved_handoff):
    function, child, target, calls = _fake_reparent_api(approved_handoff, parent=301)
    function(approved_handoff["repo"], target, child, _authorization(approved_handoff))
    assert not any(c[1] == "POST" for c in calls)


@pytest.mark.parametrize("parent", [0, 999])
def test_approved_handoff_refuses_unexpected_parent_without_replacement(approved_handoff, parent):
    function, child, target, calls = _fake_reparent_api(approved_handoff, parent=parent)
    with pytest.raises(ValueError, match="parent"):
        function(approved_handoff["repo"], target, child, _authorization(approved_handoff))
    assert not any(c[1] == "POST" for c in calls)


def test_approved_handoff_failed_readback_is_not_swallowed(approved_handoff):
    function, child, target, calls = _fake_reparent_api(approved_handoff, after=51)
    with pytest.raises(ValueError, match="parent"):
        function(approved_handoff["repo"], target, child, _authorization(approved_handoff))
    assert sum(c[1] == "POST" for c in calls) == 1


@pytest.mark.parametrize(
    "corruption",
    [
        "unapproved-registry",
        "preview-registry",
        "unapproved-decision",
        "decision-map",
        "changed-package",
        "changed-issue",
        "changed-phase",
        "registry-digest",
        "proposal-digest",
        "decision-digest",
        "unsafe-path",
    ],
)
def test_unapproved_or_mismatched_handoffs_never_authorize_replacement(
    approved_handoff, corruption
):
    f = approved_handoff
    if corruption == "unapproved-registry":
        f["registry"]["approved"] = False
    elif corruption == "preview-registry":
        f["registry"]["preview_only"] = True
    elif corruption == "unapproved-decision":
        f["decision"]["approved"] = False
    elif corruption == "decision-map":
        f["decision"]["track_map"] = {"T07": "T30"}
    elif corruption == "changed-package":
        f["successor"]["acceptance_criteria"] = ["A weakened requirement."]
    elif corruption == "changed-issue":
        f["track"]["phases"][0]["work_packages"][0]["issue_number"] = 99
    elif corruption == "changed-phase":
        f["registry"]["transfers"][0]["original_issue_manifest_record"]["phases"][0][
            "issue_number"
        ] = 99
    f["refresh"]()
    binding = f["metadata"]["acceptance_transfer_binding"]
    if corruption.endswith("-digest"):
        binding[corruption.removesuffix("-digest") + "_sha256"] = "sha256:" + "0" * 64
    elif corruption == "unsafe-path":
        f["metadata"]["acceptance_transfer_record"] = "../acceptance-transfers.json"
    f["write"](f["new_path"] + "/metadata.json", f["metadata"])
    calls = []
    f["namespace"]["approved_acceptance_reparents"].__globals__["gh_api"] = lambda *a, **kw: (
        calls.append((a, kw))
    )
    with pytest.raises(ValueError):
        _authorization(f)
    assert calls == []


def test_ordinary_and_legacy_tracks_do_not_gain_reparent_authority(approved_handoff):
    f = approved_handoff
    f["metadata"].pop("acceptance_transfer_binding")
    f["metadata"].pop("acceptance_transfer_record")
    f["write"](f["new_path"] + "/metadata.json", f["metadata"])
    authorize = f["namespace"]["approved_acceptance_reparents"]
    assert authorize(f["tmp_path"], [f["track"]], f["repo"]) == {}
    assert authorize(f["tmp_path"], [{"track_id": "T01"}], f["repo"]) == {}


def test_approved_handoff_cannot_reuse_the_predecessor_phase_as_successor(approved_handoff):
    function, child, _, calls = _fake_reparent_api(approved_handoff)
    with pytest.raises(ValueError, match="parent"):
        function(
            approved_handoff["repo"],
            {"number": 51, "id": 50051},
            child,
            _authorization(approved_handoff),
        )
    assert not any(c[1] == "POST" for c in calls)


def test_declared_successor_cannot_omit_an_approved_unfinished_package(approved_handoff):
    f = approved_handoff
    f["track"]["phases"][0]["work_packages"] = []
    with pytest.raises(ValueError, match="package"):
        f["namespace"]["approved_acceptance_reparents"](f["tmp_path"], [f["track"]], f["repo"])


def test_null_registry_digest_cannot_disable_approval_binding(approved_handoff):
    f = approved_handoff
    f["metadata"]["acceptance_transfer_binding"]["registry_sha256"] = None
    f["write"](f["new_path"] + "/metadata.json", f["metadata"])
    with pytest.raises(ValueError, match="binding"):
        _authorization(f)


def test_missing_actual_parent_fails_without_replacement(approved_handoff):
    function, child, target, calls = _fake_reparent_api(approved_handoff)
    original = function.__globals__["gh_api"]

    def missing(endpoint, **kwargs):
        if endpoint.endswith("/parent"):
            raise subprocess.CalledProcessError(1, ["fixture-parent-read"])
        return original(endpoint, **kwargs)

    function.__globals__["gh_api"] = missing
    with pytest.raises(subprocess.CalledProcessError):
        function(approved_handoff["repo"], target, child, _authorization(approved_handoff))
    assert not any(c[1] == "POST" for c in calls)


def test_child_identity_changed_after_reparent_fails_readback(approved_handoff):
    function, child, target, calls = _fake_reparent_api(approved_handoff)
    original = function.__globals__["gh_api"]

    def changed(endpoint, **kwargs):
        value = original(endpoint, **kwargs)
        if endpoint.endswith("/50") and any(c[1] == "POST" for c in calls):
            return {"number": 50, "id": 99999}
        return value

    function.__globals__["gh_api"] = changed
    with pytest.raises(ValueError, match="child"):
        function(approved_handoff["repo"], target, child, _authorization(approved_handoff))
    assert sum(c[1] == "POST" for c in calls) == 1


def test_proposed_preview_relations_never_authorize_replacement(approved_handoff):
    f = approved_handoff
    track = copy.deepcopy(f["track"])
    track["proposed_engineering_predecessor"] = track.pop("engineering_predecessor")
    track.update(preview_only=True, approved=False)
    assert f["namespace"]["approved_acceptance_reparents"](f["tmp_path"], [track], f["repo"]) == {}


def test_unapproved_transfer_stops_apply_before_any_remote_mutation(approved_handoff, monkeypatch):
    f = approved_handoff
    f["registry"]["approved"] = False
    f["refresh"]()
    manifest = f["tmp_path"] / "manifest.json"
    manifest.write_text(json.dumps({"tracks": [f["track"]], "release_blockers": []}))
    main = f["namespace"]["main"]
    events = []
    main.__globals__.update(
        ROOT=f["tmp_path"],
        MANIFEST=manifest,
        run_json=lambda *a: events.append(a),
        ensure_labels=lambda *a: events.append(a),
        ensure_issue=lambda *a, **kw: events.append((a, kw)),
    )
    monkeypatch.setattr(main.__globals__["shutil"], "which", lambda _: "/fixture/gh")
    monkeypatch.setattr(sys, "argv", ["sync", "--apply", "--repo", f["repo"]])
    with pytest.raises(ValueError, match="unapproved"):
        main()
    assert events == []


def test_ordinary_attachment_keeps_native_api_fallback(root, capsys):
    namespace = runpy.run_path(str(root / "scripts/sync_github_issues.py"))
    function = namespace["attach_native_sub_issue"]

    def unavailable(*args, **kwargs):
        raise subprocess.CalledProcessError(1, ["fixture-unavailable"])

    function.__globals__["gh_api"] = unavailable
    function("fixture/repo", 3, 100)
    assert "Native sub-issue attachment unavailable" in capsys.readouterr().out


def test_apply_uses_the_guard_and_preserves_existing_package_number(approved_handoff, monkeypatch):
    f = approved_handoff
    _, child, parent, calls = _fake_reparent_api(f)
    track = copy.deepcopy(f["track"])
    track.update(parent_title="[T29] Fixture", parent_body="Synthetic fixture")
    phase = track["phases"][0]
    phase.update(title="[T29/P2] Fixture", body="Synthetic fixture", status="partial")
    phase["work_packages"][0].update(title="[T29-P2-W03] Fixture", body="Synthetic fixture")
    manifest = f["tmp_path"] / "manifest.json"
    state = f["tmp_path"] / "state.json"
    manifest.write_text(json.dumps({"tracks": [track], "release_blockers": []}))

    def issue(_repo, **kwargs):
        title = kwargs["title"]
        return dict(
            child
            if "T29-P2-W03" in title
            else parent
            if "T29/P2" in title
            else {"number": 401, "id": 50401}
        )

    ordinary = []
    main = f["namespace"]["main"]
    main.__globals__.update(
        ROOT=f["tmp_path"],
        MANIFEST=manifest,
        STATE=state,
        run_json=lambda _: {"hosts": {}},
        ensure_labels=lambda *a: None,
        ensure_issue=issue,
        attach_native_sub_issue=lambda *a: ordinary.append(a),
    )
    monkeypatch.setattr(main.__globals__["shutil"], "which", lambda _: "/fixture/gh")
    monkeypatch.setattr(sys, "argv", ["sync", "--apply", "--repo", f["repo"]])
    assert main() == 0
    assert [c[2] for c in calls if c[1] == "POST"] == [
        {"sub_issue_id": 50050, "replace_parent": True}
    ]
    assert ordinary == [(f["repo"], 401, 50301)]
    assert json.loads(state.read_text())["tracks"]["T29"]["phases"]["P2"]["work_packages"] == {
        "T29-P2-W03": 50
    }


def test_symlink_registry_never_authorizes_replacement(approved_handoff):
    f = approved_handoff
    record = f["tmp_path"] / f["registry_path"]
    target = f["tmp_path"] / "retained.json"
    target.write_bytes(record.read_bytes())
    record.unlink()
    record.symlink_to(target)
    with pytest.raises(ValueError, match="symlink"):
        _authorization(f)


def _packages(manifest: dict[str, object]) -> list[dict[str, object]]:
    tracks = manifest["tracks"]
    assert isinstance(tracks, list)
    return [
        package
        for track in tracks
        for phase in track["phases"]
        for package in phase.get("work_packages", [])
    ]


def test_nested_work_packages_are_stable_and_phase_scoped(root: Path) -> None:
    actual = json.loads((root / ".github/issues/manifest.json").read_text(encoding="utf-8"))
    expected = build_issue_manifest(
        root,
        generated_at=actual["generated_at"],
        preserve_numbers=True,
    )
    assert actual == expected
    packages = _packages(actual)
    assert packages
    assert len({package["id"] for package in packages}) == len(packages)
    for track in actual["tracks"]:
        for phase in track["phases"]:
            for package in phase.get("work_packages", []):
                assert package["phase"] == phase["phase"]
                assert package["id"].startswith(f"{track['track_id']}-{phase['phase']}-")


def test_issue_sync_apply_path_builds_three_level_hierarchy_without_network(
    root: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    namespace = runpy.run_path(str(root / "scripts/sync_github_issues.py"))
    manifest = json.loads((root / ".github/issues/manifest.json").read_text(encoding="utf-8"))
    manifest_path = tmp_path / "manifest.json"
    state_path = tmp_path / "state.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    issue_counter = iter(range(1, 10000))
    attachments: list[tuple[int, int]] = []
    labels_seen: list[str] = []

    def fake_issue(_repo: str, **_kwargs: object) -> dict[str, int]:
        number = next(issue_counter)
        return {"number": number, "id": 100000 + number}

    def fake_labels(_repo: str, tracks: list[dict[str, object]]) -> None:
        labels_seen.extend(str(track["track_id"]) for track in tracks)

    main = namespace["main"]
    main.__globals__["MANIFEST"] = manifest_path
    main.__globals__["STATE"] = state_path
    main.__globals__["run_json"] = lambda _command: {"hosts": {}}
    main.__globals__["ensure_labels"] = fake_labels
    main.__globals__["ensure_issue"] = fake_issue
    main.__globals__["attach_native_sub_issue"] = lambda _repo, parent, child: attachments.append(
        (parent, child)
    )
    monkeypatch.setattr(main.__globals__["shutil"], "which", lambda _name: "/fixture/gh")
    monkeypatch.setattr(sys, "argv", ["sync_github_issues.py", "--apply", "--repo", "x/y"])

    assert main() == 0
    synchronized = json.loads(manifest_path.read_text(encoding="utf-8"))
    packages = _packages(synchronized)
    phase_count = sum(len(track["phases"]) for track in synchronized["tracks"])
    assert labels_seen == [track["track_id"] for track in synchronized["tracks"]]
    assert all(package["issue_number"] for package in packages)
    assert len(attachments) == phase_count + len(packages)
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["tracks"]["T10"]["phases"]["P2"]["work_packages"]
