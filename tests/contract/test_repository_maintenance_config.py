"""Guard maintenance authority and coupled source pins in the deployed files."""

import json
import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class MaintenanceConfigurationTests(unittest.TestCase):
    def test_all_central_source_references_match_the_reviewed_lock(self):
        lock = json.loads((ROOT / ".github/repository-maintenance.json").read_text())
        revision = lock["standards"]["revision"]
        self.assertRegex(revision, r"^[0-9a-f]{40}$")
        self.assertEqual(lock["repository"], "edithatogo/pelican-bench")
        self.assertEqual(lock["repository_id"], 1318907000)
        self.assertEqual(lock["standards"]["repository"], "edithatogo/repository-standards")
        conflict = (ROOT / ".github/workflows/merge-conflict-reconcile.yml").read_text()
        calls = re.findall(r"reusable-merge-conflict-reconcile\.yml@([a-z0-9]+)", conflict)
        inputs = re.findall(r"standards_revision: ([a-z0-9]+)", conflict)
        self.assertEqual(calls, [revision])
        self.assertEqual(inputs, [revision])
        workflow = (ROOT / ".github/workflows/repository-maintenance.yml").read_text()
        calls = re.findall(r"reusable-repository-maintenance\.yml@([a-z0-9]+)", workflow)
        inputs = re.findall(r"standards_revision: ([a-z0-9]+)", workflow)
        self.assertEqual(calls, [revision, revision])
        self.assertEqual(inputs, [revision, revision])

    def test_consumer_calls_central_code_without_local_executable_steps(self):
        workflow = (ROOT / ".github/workflows/repository-maintenance.yml").read_text()
        self.assertNotIn("steps:", workflow)
        self.assertNotRegex(workflow, r"(?m)^\s+run:")
        self.assertNotIn("actions/checkout", workflow)
        self.assertNotIn("scripts/repository_maintenance.py", workflow)
        self.assertEqual(workflow.count("mode: validate"), 1)
        self.assertEqual(workflow.count("mode: observe"), 1)
        self.assertIn("if: github.event_name == 'pull_request'", workflow)
        self.assertIn("if: github.event_name != 'pull_request'", workflow)
        self.assertFalse((ROOT / "scripts/repository_maintenance.py").exists())
        self.assertFalse((ROOT / "tests/contract/test_repository_maintenance.py").exists())

    def test_native_checks_and_benchmark_preservation_remain_bound(self):
        lock = json.loads((ROOT / ".github/repository-maintenance.json").read_text())
        self.assertEqual(lock["default_branch"], "main")
        self.assertEqual(lock["agent"]["track"], "t20-maturity-drift-releases-and-maintenance")
        self.assertEqual(
            lock["required_checks"],
            [
                "python (3.14)",
                "python-quality",
                "installed-wheel",
                "privacy-and-secrets",
                "renderer-bridge",
                "rust",
                "audit",
                "ontology-shacl",
            ],
        )
        self.assertTrue(lock["dependency_updates"]["native_required_checks"])
        directives = " ".join(lock["preservation_directives"])
        self.assertIn("all benchmark contracts", directives)
        self.assertIn("scripts/harness.sh", directives)
        self.assertIn(
            "no inference, write, rerun, merge, publication or release authority", directives
        )

    def test_observers_do_not_wake_each_other_or_request_write_permissions(self):
        names = {
            "Repository maintenance",
            "Reusable repository maintenance",
            "Merge conflict reconciliation",
        }
        for filename in ("repository-maintenance.yml", "merge-conflict-reconcile.yml"):
            text = (ROOT / ".github/workflows" / filename).read_text()
            self.assertNotRegex(text, r"(?m)^\s+pull_request_target:")
            self.assertNotIn("secrets:", text)
            self.assertNotIn("secrets.", text)
            self.assertNotRegex(text, r"(?m)^\s+[a-z-]+: write\s*(?:#.*)?$")
            wakeup = re.search(r"(?ms)^  workflow_run:.*?(?=^  \w|^\w|\Z)", text)
            self.assertIsNotNone(wakeup)
            for name in names:
                self.assertNotIn(name, wakeup.group())
            self.assertNotRegex(wakeup.group(), r"workflows:\s*\[\s*['\"]\*['\"]")

    def test_agent_lane_is_bounded_and_does_not_claim_execution(self):
        lock = json.loads((ROOT / ".github/repository-maintenance.json").read_text())
        self.assertEqual(lock["agent"]["mode"], "handoff_only")
        self.assertEqual(lock["agent"]["max_prs_per_run"], 2)
        self.assertEqual(lock["agent"]["max_repair_iterations"], 2)
        self.assertEqual(lock["dependency_updates"]["owner"], "renovate")

    def test_renovate_merges_only_quality_tool_patches_and_pins(self):
        config = json.loads((ROOT / "renovate.json").read_text())
        project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
        quality = {
            "coverage",
            "hypothesis",
            "basedpyright",
            "mutmut",
            "pytest",
            "pytest-cov",
            "pytest-randomly",
            "pytest-timeout",
            "pytest-xdist",
            "ruff",
            "ty",
        }
        runtime = {re.split(r"[\[<>=!~; ]", item)[0] for item in project["dependencies"]}
        self.assertTrue(quality.isdisjoint(runtime))
        self.assertIn("github>edithatogo/renovate-config", config["extends"])
        self.assertFalse(config["automerge"])
        self.assertFalse(config["lockFileMaintenance"]["automerge"])
        self.assertEqual(config["rebaseWhen"], "behind-base-branch")
        rules = config["packageRules"]
        self.assertEqual(rules[0]["matchPackageNames"], ["*"])
        self.assertIs(rules[0]["automerge"], False)
        eligible = [rule for rule in rules if rule.get("automerge") is True]
        self.assertEqual(len(eligible), 1)
        self.assertEqual(set(eligible[0]["matchPackageNames"]), quality)
        self.assertEqual(eligible[0]["matchManagers"], ["pep621"])
        self.assertEqual(eligible[0]["matchFileNames"], ["pyproject.toml"])
        self.assertEqual(eligible[0]["matchDepTypes"], ["project.optional-dependencies"])
        self.assertEqual(set(eligible[0]["matchUpdateTypes"]), {"patch", "pin"})
        self.assertEqual(eligible[0]["automergeType"], "pr")
        self.assertIs(eligible[0]["platformAutomerge"], True)

    def test_coupled_pin_is_excluded_from_single_field_bot_updates(self):
        config = json.loads((ROOT / "renovate.json").read_text())
        controls = [
            rule
            for rule in config["packageRules"]
            if rule.get("matchPackageNames") == ["edithatogo/repository-standards"]
        ]
        self.assertEqual(len(controls), 1)
        self.assertIs(controls[0]["enabled"], False)
        self.assertEqual(
            set(controls[0]["matchFileNames"]),
            {
                ".github/workflows/repository-maintenance.yml",
                ".github/workflows/merge-conflict-reconcile.yml",
                ".github/workflows/privacy-secrets.yml",
            },
        )

    def test_bootstrap_discovery_excludes_historical_requirements_and_requires_review(self):
        config = json.loads((ROOT / "renovate.json").read_text())
        self.assertIn("pip_requirements", config["enabledManagers"])
        scope = config["pip_requirements"]["includePaths"]
        self.assertEqual(scope, ["tooling/uv-bootstrap-requirements.txt"])
        # managerFilePatterns is additive in Renovate; it is not an allowlist.
        # A manager-scoped includePaths avoids altering retained evidence exports.
        historical = ROOT / "benchmark/evidence/review-2026-12-15/dependency-core-requirements.txt"
        self.assertTrue(historical.is_file())
        self.assertNotIn(historical.relative_to(ROOT).as_posix(), scope)
        rules = [
            rule for rule in config["packageRules"] if "uv" in rule.get("matchPackageNames", [])
        ]
        self.assertEqual(len(rules), 1)
        rule = rules[0]
        self.assertEqual(set(rule["matchManagers"]), {"pip_requirements", "dockerfile"})
        self.assertEqual(set(rule["matchPackageNames"]), {"uv", "ghcr.io/astral-sh/uv"})
        self.assertEqual(
            set(rule["matchFileNames"]),
            {
                "tooling/uv-bootstrap-requirements.txt",
                "envs/pelican-canvas-openenv/Dockerfile",
                "hf/openenv/deployment/Dockerfile",
            },
        )
        self.assertIs(rule["automerge"], False)
        self.assertIs(rule["platformAutomerge"], False)
        self.assertTrue(rule["groupName"])
        self.assertNotIn("postUpgradeTasks", rule)


if __name__ == "__main__":
    unittest.main()
