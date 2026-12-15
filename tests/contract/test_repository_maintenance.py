"""Adapter boundaries; upstream policy behavior is tested in the pinned source job."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "repository_maintenance", ROOT / "scripts/repository_maintenance.py"
)
assert SPEC is not None and SPEC.loader is not None
maintenance = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(maintenance)

SOURCE = "a" * 40
HEAD = "b" * 40
STANDARDS = "6b9674be130517fcad26ee6225bb2f9c1c6fe5af"


def config() -> dict:
    return {
        "schema_version": 1,
        "repository": "edithatogo/pelican-bench",
        "repository_id": 1318907000,
        "standards": {"repository": "edithatogo/repository-standards", "revision": STANDARDS},
        "agent": {
            "mode": "handoff_only",
            "max_prs_per_run": 2,
            "max_repair_iterations": 2,
            "track": "t20-maturity-drift-releases-and-maintenance",
        },
    }


def planned(number: int = 7, disposition: str = "inspect_merge_candidate") -> dict:
    return {"number": number, "head_sha": HEAD, "base_sha": SOURCE, "disposition": disposition}


def run() -> dict:
    return {
        "workflow_id": 2,
        "run_id": 3,
        "attempt": 1,
        "status": "completed",
        "conclusion": "success",
    }


def subject(number: int = 7, **changes) -> dict:
    return {
        "kind": "pr",
        "number": number,
        "head_sha": HEAD,
        "base_sha": SOURCE,
        "refs_stable": True,
        "historical_only": False,
        "run_coverage": {"complete": True},
        "state": "exact_runs_observed",
        "runs": [run()],
        **changes,
    }


def intake_result(subjects: list[dict] | None = None) -> dict:
    return {
        "state": "observed",
        "repository": maintenance.REPOSITORY,
        "repository_id": maintenance.REPOSITORY_ID,
        "enumeration_complete": True,
        "subjects": [subject()] if subjects is None else subjects,
        "write_authorized": False,
        "rerun_authorized": False,
        "merge_authorized": False,
        "repair_verified": False,
        "all_checks_green_verified": False,
        "continuation_write_authorized": False,
    }


class AdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.planner = SimpleNamespace(
            load_observations=Mock(side_effect=json.loads),
            plan=Mock(
                return_value={
                    "mode": "plan_only",
                    "write_authorized": False,
                    "pull_requests": [planned()],
                }
            ),
        )
        self.intake = SimpleNamespace(
            inspect=Mock(return_value=intake_result()),
            CONCLUSIONS=frozenset({"success", "failure", "startup_failure"}),
            STATUSES=frozenset({"completed", "in_progress"}),
        )
        self.metadata = {
            "id": maintenance.REPOSITORY_ID,
            "full_name": maintenance.REPOSITORY,
            "default_branch": "main",
            "visibility": "public",
            "private": False,
            "archived": False,
            "disabled": False,
            "fork": False,
        }
        self.main_ref = {"ref": "refs/heads/main", "object": {"type": "commit", "sha": SOURCE}}
        self.paths: list[str] = []

    def get(self, path: str, **_query) -> dict:
        self.paths.append(path)
        if path == "/repos/" + maintenance.REPOSITORY:
            return copy.deepcopy(self.metadata)
        self.assertEqual(path, "/repos/" + maintenance.REPOSITORY + "/git/ref/heads/main")
        return copy.deepcopy(self.main_ref)

    def collect(self, raw: bytes = b'[{"number":7}]') -> tuple[dict, dict]:
        return maintenance.collect(
            config(), SOURCE, self.planner, self.intake, self.get, lambda: raw
        )

    def test_delegates_to_exact_central_policies_and_never_confers_authority(self) -> None:
        raw = b'[{"number":7,"title":"ignored provider prose"}]'
        receipt, queue = self.collect(raw)
        self.planner.load_observations.assert_called_once_with(raw)
        self.planner.plan.assert_called_once_with(json.loads(raw), "main")
        self.intake.inspect.assert_called_once_with(self.get, "pelican-bench")
        self.assertEqual(
            queue["receipt_sha256"], hashlib.sha256(maintenance.encode(receipt)).hexdigest()
        )
        self.assertEqual(len(queue["tasks"]), 1)
        for item in (receipt, queue, queue["tasks"][0]):
            self.assertEqual(item["repository_id"], maintenance.REPOSITORY_ID)
            self.assertEqual(item["source_revision"], SOURCE)
            self.assertEqual(item["standards_revision"], STANDARDS)
            self.assertEqual(item["agent_execution_status"], "not_executed")
            for flag in (
                "write_authorized",
                "merge_authorized",
                "rerun_authorized",
                "inference_authorized",
                "repair_verified",
                "all_checks_green_verified",
            ):
                self.assertIs(item[flag], False)
        self.assertIs(receipt["snapshot_complete"], False)
        self.assertIs(receipt["applicable_checks_complete"], False)
        self.assertNotIn("ignored provider prose", maintenance.encode([receipt, queue]).decode())
        self.assertEqual(
            self.paths,
            [
                "/repos/" + maintenance.REPOSITORY,
                "/repos/" + maintenance.REPOSITORY + "/git/ref/heads/main",
            ]
            * 2,
        )

    def test_central_holds_and_unknown_state_never_become_agent_tasks(self) -> None:
        # Draft, fork, label/review holds and unknown mergeability are central policy outputs.
        for disposition in ("hold", "wait"):
            with self.subTest(disposition=disposition):
                self.planner.plan.return_value["pull_requests"] = [planned(disposition=disposition)]
                receipt, queue = self.collect()
                self.assertEqual(receipt["pull_requests"][0]["disposition"], disposition)
                self.assertEqual(queue["tasks"], [])

    def test_overflow_is_explicit_and_is_never_truncated_into_an_empty_or_complete_plan(
        self,
    ) -> None:
        receipt, queue = self.collect(json.dumps([{}] * 101).encode())
        self.assertEqual(
            receipt["pr_inventory"],
            {"state": "capped", "complete": False, "count": 101, "maximum": 100},
        )
        self.assertIn("pr_inventory_overflow", receipt["holds"])
        self.assertEqual(queue["tasks"], [])
        self.planner.plan.assert_not_called()
        self.intake.inspect.assert_not_called()

    def test_unknown_malformed_and_oversized_inventory_fail_without_echoing_input(self) -> None:
        for raw in (
            b"{}",
            b'[{"number":1,"number":2}]',
            b"[NaN]",
            b"\xff",
            b"[",
            b" " * (maintenance.MAX_INPUT_BYTES + 1),
            json.dumps([{}] * 102).encode(),
        ):
            with self.subTest(size=len(raw)), self.assertRaises(maintenance.ObservationError):
                self.collect(raw)
        self.planner.plan.side_effect = ValueError("secret provider prose")
        with self.assertRaisesRegex(maintenance.ObservationError, "^pr_observation_invalid$"):
            self.collect()

    def test_empty_inventory_is_complete_but_grants_no_ci_acceptance(self) -> None:
        self.planner.plan.return_value["pull_requests"] = []
        receipt, queue = self.collect(b"[]")
        self.assertTrue(receipt["pr_inventory"]["complete"])
        self.assertEqual(receipt["pr_inventory"]["count"], 0)
        self.assertFalse(receipt["applicable_checks_complete"])
        self.assertEqual(queue["tasks"], [])

    def test_changed_repository_or_default_branch_identity_fails_closed(self) -> None:
        for key, value in (
            ("id", 17),
            ("id", True),
            ("full_name", "another/project"),
            ("default_branch", "release"),
            ("private", True),
            ("archived", True),
        ):
            previous = self.metadata[key]
            with self.subTest(key=key):
                self.metadata[key] = value
                with self.assertRaisesRegex(
                    maintenance.ObservationError, "repository_identity_changed"
                ):
                    self.collect()
            self.metadata[key] = previous
        self.main_ref["object"]["sha"] = "c" * 40
        with self.assertRaisesRegex(
            maintenance.ObservationError, "default_branch_revision_changed"
        ):
            self.collect()

    def test_default_branch_is_rechecked_after_collection(self) -> None:
        def changed_during_intake(*_args, **_kwargs):
            self.main_ref["object"]["sha"] = "c" * 40
            return intake_result()

        self.intake.inspect.side_effect = changed_during_intake
        with self.assertRaisesRegex(
            maintenance.ObservationError, "default_branch_revision_changed"
        ):
            self.collect()

    def test_pr_identity_mismatch_or_incomplete_ref_evidence_cannot_be_handed_off(self) -> None:
        cases = [
            ([], "unobserved"),
            ([subject(), subject()], "unobserved"),
            ([subject(head_sha="c" * 40)], "revision_changed"),
            ([subject(base_sha="c" * 40)], "revision_changed"),
            ([subject(refs_stable=False)], "refs_unverified"),
            ([subject(historical_only=True)], "refs_unverified"),
            ([subject(run_coverage={"complete": False})], "run_coverage_incomplete"),
            ([subject(state="unknown")], "unobserved"),
        ]
        for subjects, reason in cases:
            with self.subTest(reason=reason, subjects=subjects):
                self.intake.inspect.return_value = intake_result(subjects)
                receipt, queue = self.collect()
                self.assertEqual(receipt["pull_requests"][0]["ci_binding"], reason)
                self.assertEqual(queue["tasks"], [])

    def test_no_exact_ci_runs_becomes_only_a_coverage_inspection(self) -> None:
        self.intake.inspect.return_value = intake_result(
            [subject(state="no_exact_run_seen", runs=[])]
        )
        receipt, queue = self.collect()
        self.assertFalse(receipt["applicable_checks_complete"])
        self.assertEqual(queue["tasks"][0]["task_class"], "ci_coverage_inspection")
        self.assertFalse(queue["merge_authorized"])

    def test_incomplete_or_wrong_repository_intake_does_not_enqueue(self) -> None:
        for changes in (
            {"enumeration_complete": False},
            {"repository_id": 1},
            {"write_authorized": True},
            {"subjects": None},
            {"state": "excluded"},
        ):
            with self.subTest(changes=changes):
                self.intake.inspect.return_value = {**intake_result(), **changes}
                receipt, queue = self.collect()
                self.assertFalse(receipt["ci_inventory_complete"])
                self.assertEqual(queue["tasks"], [])
        self.intake.inspect.side_effect = ValueError("private provider message")
        receipt, queue = self.collect()
        self.assertNotIn("private provider message", maintenance.encode([receipt, queue]).decode())
        self.assertEqual(queue["tasks"], [])
        self.intake.inspect.side_effect = None
        self.intake.inspect.return_value = None
        receipt, queue = self.collect()
        self.assertIn("ci_observation_unavailable", receipt["holds"])
        self.assertEqual(queue["tasks"], [])

    def test_planner_cannot_upgrade_authority(self) -> None:
        self.planner.plan.return_value["write_authorized"] = True
        with self.assertRaisesRegex(maintenance.ObservationError, "planner_authority_changed"):
            self.collect()

    def test_queue_is_bounded_prioritized_and_repeated_tasks_have_stable_identity(self) -> None:
        rows = [
            planned(8, "inspect_merge_candidate"),
            planned(4, "inspect_conflict"),
            planned(9, "inspect_checks"),
        ]
        self.planner.plan.return_value["pull_requests"] = rows
        self.intake.inspect.return_value = intake_result([subject(row["number"]) for row in rows])
        _, queue = self.collect(json.dumps([{}] * 3).encode())
        _, repeated = self.collect(json.dumps([{}] * 3).encode())
        self.assertEqual([task["number"] for task in queue["tasks"]], [9, 4])
        self.assertEqual(queue["tasks"], repeated["tasks"])
        self.assertEqual(queue["max_repair_iterations"], 2)

    def test_artifacts_omit_raw_pr_text_labels_logs_and_provider_diagnostics(self) -> None:
        leak = "UNTRUSTED_SECRET_PROSE"
        self.planner.plan.return_value["pull_requests"][0].update(
            title=leak, body=leak, labels=[leak]
        )
        self.intake.inspect.return_value["subjects"][0]["runs"] = [
            {**run(), "diagnosis": leak, "name": leak, "path": leak, "logs": leak, "status": leak},
            {**run(), "workflow_id": leak},
        ]
        receipt, queue = self.collect(json.dumps([{"title": leak, "body": leak}]).encode())
        self.assertNotIn(leak, maintenance.encode([receipt, queue]).decode())
        self.assertEqual(receipt["pull_requests"][0]["diagnostics"][0]["diagnosis"], "unclassified")

    def test_run_diagnostics_are_bounded_and_main_subject_is_exact(self) -> None:
        rows = [
            subject(runs=[run()] * 100),
            {
                "kind": "branch",
                "ref": "main",
                "head_sha": SOURCE,
                "refs_stable": True,
                "historical_only": False,
                "runs": [run()],
            },
        ]
        self.intake.inspect.return_value = intake_result(rows)
        receipt, _ = self.collect()
        self.assertEqual(
            len(receipt["pull_requests"][0]["diagnostics"]), maintenance.MAX_RUNS_PER_SUBJECT
        )
        self.assertEqual(len(receipt["default_branch_diagnostics"]), 1)


class LocalBoundaryTests(unittest.TestCase):
    def test_config_retains_limits_and_accepts_consumer_specific_extra_fields(self) -> None:
        value = config()
        value["required_checks"] = ["python (3.14)"]
        self.assertEqual(maintenance.validate_config(value), value)
        for changes in (
            {"max_prs_per_run": 3},
            {"max_repair_iterations": 3},
            {"max_prs_per_run": True},
            {"mode": "execute"},
            {"track": "T99"},
        ):
            candidate = config()
            candidate["agent"].update(changes)
            with self.subTest(changes=changes), self.assertRaises(maintenance.ObservationError):
                maintenance.validate_config(candidate)
        for value in (
            None,
            {},
            {**config(), "repository_id": 2},
            {**config(), "schema_version": True},
        ):
            with self.subTest(value=value), self.assertRaises(maintenance.ObservationError):
                maintenance.validate_config(value)

    def test_only_a_fixed_read_only_gh_command_is_invoked(self) -> None:
        with patch.object(maintenance, "run_bounded", return_value=b"[]") as call:
            self.assertEqual(maintenance.read_inventory(), b"[]")
        args = call.call_args.args[0]
        self.assertEqual(args[:4], ["gh", "pr", "list", "--repo"])
        self.assertEqual(args[4], maintenance.REPOSITORY)
        self.assertEqual(args[args.index("--limit") + 1], "101")
        self.assertNotIn("title", args[-1])
        self.assertNotIn("body", args[-1])

    def test_subprocess_output_time_exit_and_error_prose_are_bounded(self) -> None:
        result = maintenance.run_bounded([sys.executable, "-c", "print('okay')"], maximum=10)
        self.assertEqual(result, b"okay\n")
        for code, kwargs, reason in (
            ("print('x' * 1000)", {"maximum": 20}, "command_output_budget"),
            ("import time; time.sleep(5)", {"timeout": 0.1}, "command_timeout"),
            (
                "import sys; print('private', file=sys.stderr); sys.exit(2)",
                {},
                "command_unavailable",
            ),
        ):
            with (
                self.subTest(reason=reason),
                self.assertRaisesRegex(maintenance.ObservationError, "^" + reason + "$"),
            ):
                maintenance.run_bounded([sys.executable, "-c", code], **kwargs)

    def test_standards_revision_or_dirty_source_is_rejected_before_import(self) -> None:
        with (
            patch.object(maintenance, "local_revision", return_value="c" * 40),
            self.assertRaisesRegex(maintenance.ObservationError, "standards_revision_changed"),
        ):
            maintenance.load_standards(Path(), STANDARDS)
        with (
            patch.object(maintenance, "local_revision", return_value=STANDARDS),
            patch.object(
                maintenance, "run_bounded", return_value=b" M scripts/pr_integration_plan.py"
            ),
            self.assertRaisesRegex(maintenance.ObservationError, "standards_checkout_changed"),
        ):
            maintenance.load_standards(Path(), STANDARDS)

    def test_wrong_import_origin_is_rejected_and_import_path_restored(self) -> None:
        previous = sys.path.copy()
        with (
            patch.object(maintenance, "local_revision", return_value=STANDARDS),
            patch.object(maintenance, "run_bounded", return_value=b""),
            patch.object(
                maintenance.importlib,
                "import_module",
                return_value=SimpleNamespace(__file__="/untrusted/helper.py"),
            ),
            self.assertRaisesRegex(maintenance.ObservationError, "standards_import_origin"),
        ):
            maintenance.load_standards(Path(), STANDARDS)
        self.assertEqual(sys.path, previous)

    def test_import_failure_is_sanitized_and_trusted_import_returns_actual_modules(self) -> None:
        root = Path.cwd().resolve()
        before = sys.path.copy()
        with (
            patch.object(maintenance, "local_revision", return_value=STANDARDS),
            patch.object(maintenance, "run_bounded", return_value=b""),
            patch.object(
                maintenance.importlib, "import_module", side_effect=ImportError("private text")
            ),
            self.assertRaisesRegex(maintenance.ObservationError, "^standards_import_unavailable$"),
        ):
            maintenance.load_standards(root, STANDARDS)
        self.assertEqual(sys.path, before)
        modules = {}

        def module(name):
            result = SimpleNamespace(__file__=str(root / "scripts" / (name + ".py")))
            modules[name] = result
            return result

        with (
            patch.object(maintenance, "local_revision", return_value=STANDARDS),
            patch.object(maintenance, "run_bounded", return_value=b""),
            patch.object(maintenance.importlib, "import_module", side_effect=module),
        ):
            planner, intake = maintenance.load_standards(root, STANDARDS)
        self.assertIs(planner, modules["pr_integration_plan"])
        self.assertIs(intake, modules["public_ci_failure_intake"])

    def test_local_revision_rejects_non_sha_output_and_unavailable_commands(self) -> None:
        for value in (b"private text\n", b"a" * 39, b"\xff" * 40):
            with (
                patch.object(maintenance, "run_bounded", return_value=value),
                self.assertRaisesRegex(maintenance.ObservationError, "^checkout_revision$"),
            ):
                maintenance.local_revision(Path())
        with patch.object(maintenance, "run_bounded", return_value=SOURCE.encode() + b"\n"):
            self.assertEqual(maintenance.local_revision(Path()), SOURCE)
        with self.assertRaisesRegex(maintenance.ObservationError, "^command_unavailable$"):
            maintenance.run_bounded(["/nonexistent-maintenance-test-command"])

    def test_artifacts_replace_previous_state_and_bind_the_exact_receipt(self) -> None:
        receipt = maintenance.base_receipt(config(), SOURCE)
        receipt["holds"] = ["observation_unavailable"]
        queue = maintenance.queue_document(config(), receipt, [])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "agent-work-queue.json").write_text('{"tasks":["stale"]}')
            maintenance.write_artifacts(root, receipt, queue)
            self.assertEqual(json.loads((root / "agent-work-queue.json").read_text())["tasks"], [])
            self.assertEqual(
                queue["receipt_sha256"],
                hashlib.sha256((root / "maintenance-receipt.json").read_bytes()).hexdigest(),
            )
            self.assertEqual(len(list(root.iterdir())), 2)
        with self.assertRaisesRegex(maintenance.ObservationError, "artifact_budget"):
            maintenance.encode({"data": "x" * maintenance.MAX_ARTIFACT_BYTES})


class CommandLineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        (self.root / ".github").mkdir()
        (self.root / ".github/repository-maintenance.json").write_text(json.dumps(config()))
        self.output = self.root / "artifacts"
        self.argv = [
            "--standards-root",
            str(self.root / "standards"),
            "--output-dir",
            str(self.output),
        ]
        self.patches = [
            patch.object(
                maintenance, "__file__", str(self.root / "scripts/repository_maintenance.py")
            ),
            patch.object(maintenance, "local_revision", return_value=SOURCE),
            patch.object(maintenance, "run_bounded", return_value=b""),
            patch.object(
                maintenance,
                "load_standards",
                return_value=(SimpleNamespace(), SimpleNamespace(get_public=Mock())),
            ),
        ]
        self.mocks = [item.start() for item in self.patches]
        for item in self.patches:
            self.addCleanup(item.stop)

    def test_configuration_only_performs_no_collection_and_creates_no_observations(self) -> None:
        with (
            patch.object(maintenance, "collect") as collect,
            patch("sys.stdout", new_callable=io.StringIO) as output,
        ):
            self.assertEqual(maintenance.main([*self.argv, "--validate-only"]), 0)
        collect.assert_not_called()
        self.assertIn("MAINTENANCE_CONFIGURATION_OK", output.getvalue())
        self.assertFalse(self.output.exists())

    def test_cli_writes_bound_sanitized_receipt_for_success(self) -> None:
        receipt = maintenance.base_receipt(config(), SOURCE)
        receipt["state"] = "observed"
        queue = maintenance.queue_document(config(), receipt, [])
        with (
            patch.object(maintenance, "collect", return_value=(receipt, queue)) as collect,
            patch("sys.stdout", new_callable=io.StringIO),
        ):
            self.assertEqual(maintenance.main(self.argv), 0)
        collect.assert_called_once()
        self.assertEqual(
            json.loads((self.output / "maintenance-receipt.json").read_text()), receipt
        )
        self.assertEqual(json.loads((self.output / "agent-work-queue.json").read_text()), queue)

    def test_invalid_config_replaces_stale_queue_with_unverified_empty_receipt(self) -> None:
        (self.root / ".github/repository-maintenance.json").write_text('{"private":"NOT_FOR_LOGS"}')
        self.output.mkdir()
        (self.output / "agent-work-queue.json").write_text('{"tasks":["stale"]}')
        with patch("sys.stdout", new_callable=io.StringIO) as output:
            self.assertEqual(maintenance.main(self.argv), 1)
        queue = json.loads((self.output / "agent-work-queue.json").read_text())
        self.assertEqual(queue["tasks"], [])
        self.assertIsNone(queue["standards_revision"])
        self.assertEqual(queue["maximum_tasks"], 0)
        self.assertNotIn("NOT_FOR_LOGS", output.getvalue())

    def test_changed_source_or_provider_failure_retains_only_fixed_error_codes(self) -> None:
        self.mocks[2].return_value = b" M scripts/repository_maintenance.py\n"
        with (
            patch.object(maintenance, "collect") as collect,
            patch("sys.stdout", new_callable=io.StringIO),
        ):
            self.assertEqual(maintenance.main(self.argv), 1)
        collect.assert_not_called()
        self.assertEqual(
            json.loads((self.output / "maintenance-receipt.json").read_text())["holds"],
            ["consumer_source_changed"],
        )
        self.mocks[2].return_value = b""
        with (
            patch.object(maintenance, "collect", side_effect=ValueError("PRIVATE_PROVIDER_PROSE")),
            patch("sys.stdout", new_callable=io.StringIO) as output,
        ):
            self.assertEqual(maintenance.main(self.argv), 1)
        receipt = json.loads((self.output / "maintenance-receipt.json").read_text())
        self.assertEqual(receipt["holds"], ["observation_unavailable"])
        self.assertNotIn("PRIVATE_PROVIDER_PROSE", output.getvalue())


if __name__ == "__main__":
    unittest.main()
