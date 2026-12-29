"""A source mutation needs successful baseline and real test-body evidence."""

from __future__ import annotations

import hashlib
import json
import os
import runpy
import subprocess
import textwrap
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract


@pytest.fixture
def campaign(root: Path):
    return runpy.run_path(str(root / "scripts/run_source_mutation_campaign.py"))


def test_v2_plan_covers_declared_inventory_and_preserves_v1_cases(campaign, root: Path) -> None:
    original = root / "benchmark/mutation/source-campaign-v1.json"
    assert hashlib.sha256(original.read_bytes()).hexdigest() == (
        "185494893e549e487d9efeadca37e975934c228ad37038ca83279faf7651f76e"
    )
    v1 = campaign["read_plan"](original)
    v2 = campaign["read_plan"](root / "benchmark/mutation/source-campaign-v2.json")
    assert v2["cases"][: len(v1["cases"])] == v1["cases"]
    assert len(v2["cases"]) == 54 <= campaign["MAX_CASES"]
    assert v2["native_counts"] == v1["native_counts"]
    inputs = campaign["snapshot_inputs"](root, v2)
    inventory = campaign["decorated_inventory"](inputs, v2)
    assert len(inventory) == 29
    assert sum(len(item["declared_methods"]) for item in inventory) == 36
    assert sum(not item["declared_methods"] for item in inventory) == 5
    assert not any(item["unselected_methods"] for item in inventory)


def test_provider_recheck_plan_binds_the_current_adapter_source(campaign, root: Path) -> None:
    plan = campaign["read_plan"](root / "benchmark/mutation/provider-redaction-survivors-v1.json")
    assert len(plan["cases"]) == 11
    assert {case["source"] for case in plan["cases"]} == {"src/pelicanbench/adapters.py"}
    assert {case["target"] for case in plan["cases"]} == {"_redact_provider_secret"}
    campaign["snapshot_inputs"](root, plan)


def test_method_patch_preserves_dataclass_and_staticmethod_headers(campaign) -> None:
    source = (
        "from dataclasses import dataclass\n"
        "@dataclass(frozen=True, slots=True)\n"
        "class Value:\n"
        "    number: int\n"
        "    @staticmethod\n"
        "    def result(value: int) -> int:\n"
        "        return value + 1\n"
    )
    changed = campaign["patch_source"](source, "Value.result", "value + 1", "value - 1")
    assert changed == source.replace("value + 1", "value - 1")
    assert "@dataclass(frozen=True, slots=True)" in changed
    assert "@staticmethod" in changed


@pytest.mark.parametrize(
    ("before", "after"),
    [("value: int", "value: str"), ("missing", "1"), ("value + 1", "(")],
)
def test_patch_rejects_signature_missing_site_and_invalid_source(campaign, before, after) -> None:
    source = "def result(value: int) -> int:\n    return value + 1\n"
    with pytest.raises(ValueError):
        campaign["patch_source"](source, "result", before, after)


def test_patch_offsets_handle_utf8_without_changing_adjacent_code(campaign) -> None:
    source = 'label = "pélican"\ndef result():\n    label = "羽"; return 1\n'
    assert campaign["patch_source"](source, "result", "return 1", "return 2") == source.replace(
        "return 1", "return 2"
    )


def _trial(*, failed: bool = False) -> dict:
    return {
        "returncode": 1 if failed else 0,
        "timed_out": False,
        "import_verified": True,
        "target_sha256_verified": True,
        "selected_tests": ["tests/test_contract.py::test_behavior"],
        "calls": [
            {
                "nodeid": "tests/test_contract.py::test_behavior",
                "outcome": "failed" if failed else "passed",
                "target_calls": 1,
            }
        ],
        "non_call_failures": [],
        "collection_errors": [],
    }


def test_only_executed_behavior_failure_is_a_killed_mutant(campaign) -> None:
    assert campaign["classify"](_trial(), _trial(failed=True)) == "killed"
    assert campaign["classify"](_trial(), _trial()) == "survived"


@pytest.mark.parametrize("field", ["import_verified", "target_sha256_verified"])
def test_wrong_import_or_modified_target_is_infrastructure_error(campaign, field: str) -> None:
    trial = _trial(failed=True)
    trial[field] = False
    assert campaign["classify"](_trial(), trial) == "infrastructure-error"


def test_failed_baseline_and_unexecuted_target_cannot_count_as_killed(campaign) -> None:
    assert campaign["classify"](_trial(failed=True), _trial(failed=True)) == "baseline-failed"
    trial = _trial(failed=True)
    trial["calls"][0]["target_calls"] = 0
    assert campaign["classify"](_trial(), trial) == "infrastructure-error"


def test_timeout_and_collection_error_are_retained_separately(campaign) -> None:
    timed = _trial(failed=True)
    timed["timed_out"] = True
    assert campaign["classify"](_trial(), timed) == "timeout"
    broken = _trial(failed=True)
    broken["collection_errors"] = ["test module could not import"]
    assert campaign["classify"](_trial(), broken) == "infrastructure-error"


@pytest.mark.parametrize("problem", ["skipped", "setup", "missing", "unexpected", "output"])
def test_incomplete_or_unrelated_test_execution_cannot_count_as_a_kill(campaign, problem) -> None:
    trial = _trial(failed=True)
    if problem == "skipped":
        trial["calls"][0]["outcome"] = "skipped"
    elif problem == "setup":
        trial["non_call_failures"] = [{"nodeid": trial["selected_tests"][0], "phase": "setup"}]
    elif problem == "missing":
        trial["calls"] = []
    elif problem == "unexpected":
        trial["selected_tests"] = ["tests/test_contract.py::test_other"]
        trial["calls"][0]["nodeid"] = trial["selected_tests"][0]
    else:
        trial["output_limit_exceeded"] = True
    assert campaign["classify"](_trial(), trial) == "infrastructure-error"


@pytest.fixture
def miniature(root: Path, tmp_path: Path):
    project = tmp_path / "project"
    source = (
        b"from dataclasses import dataclass\n"
        b"@dataclass(frozen=True, slots=True)\n"
        b"class Value:\n"
        b"    number: int\n"
        b"    @property\n"
        b"    def result(self) -> int:\n"
        b"        return self.number + 1\n"
    )
    test = (
        b"from pelicanbench.example import Value\n"
        b"def test_value():\n"
        b"    assert not hasattr(Value(1), '__dict__')\n"
        b"    assert Value(1).result == 2\n"
    )
    inputs = {
        "src/pelicanbench/__init__.py": b"",
        "src/pelicanbench/example.py": source,
        "tests/test_example.py": test,
    }
    for relative, value in inputs.items():
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value)
    scripts = project / "scripts"
    scripts.mkdir()
    plugin = (root / "scripts/source_mutation_witness.py").read_bytes()
    (scripts / "source_mutation_witness.py").write_bytes(plugin)
    case = {
        "id": "property-body",
        "source": "src/pelicanbench/example.py",
        "source_sha256": hashlib.sha256(source).hexdigest(),
        "target": "Value.result",
        "before": "self.number + 1",
        "after": "self.number - 1",
        "tests": ["tests/test_example.py"],
        "group": "decorated-method",
        "expectation": "killed",
    }
    plan = project / "plan.json"
    plan.write_text(json.dumps({"schema_version": "1.0.0", "cases": [case]}))
    return project, inputs, plugin, case, plan


def test_real_campaign_preserves_decorators_and_witnesses_test_body(
    campaign, miniature, tmp_path: Path
) -> None:
    project, inputs, _, case, plan = miniature
    output = tmp_path / "results"
    receipt = campaign["run_campaign"](project, plan, output, tmp_path / "workspaces")
    assert receipt["complete"] is True
    assert receipt["expectations_met"] is True
    assert receipt["counts"] == {"killed": 1}
    assert receipt["native_mutmut_counts_unchanged"] is True
    assert receipt["canonical_targets_unchanged"] is True
    assert receipt["decorated_class_inventory"] == [
        {
            "source": case["source"],
            "class": "Value",
            "decorators": ["dataclass(frozen=True, slots=True)"],
            "declared_methods": ["Value.result"],
            "selected_methods": ["Value.result"],
            "unselected_methods": [],
        }
    ]
    for relative, value in inputs.items():
        assert (project / relative).read_bytes() == value
    assert not list((tmp_path / "workspaces").iterdir())
    baseline = json.loads((output / "baseline-01/trial.json").read_text())
    trial = json.loads((output / "property-body/trial.json").read_text())
    assert baseline["returncode"] == 0
    assert trial["returncode"] == 1
    assert trial["import_verified"] is True
    assert trial["target_sha256_verified"] is True
    assert trial["calls"] == [
        {"nodeid": "tests/test_example.py::test_value", "outcome": "failed", "target_calls": 1}
    ]
    assert (
        "@dataclass(frozen=True, slots=True)"
        in (output / "property-body/mutated-source.py").read_text()
    )
    with pytest.raises(FileExistsError):
        campaign["run_campaign"](project, plan, output, tmp_path / "workspaces")
    assert (project / case["source"]).read_bytes() == inputs[case["source"]]


@pytest.mark.parametrize("failure", ["collection", "setup", "unwitnessed", "timeout"])
def test_real_broken_infrastructure_and_missing_body_are_retained(
    campaign, miniature, tmp_path: Path, failure: str
) -> None:
    _, inputs, plugin, case, _ = miniature
    source = inputs[case["source"]]
    tests = {
        "collection": b"raise ImportError('fixture dependency unavailable')\n",
        "setup": (
            b"import pytest\nfrom pelicanbench.example import Value\n"
            b"@pytest.fixture(autouse=True)\ndef broken():\n    raise RuntimeError('setup')\n"
            b"def test_value():\n    assert Value(1).result == 2\n"
        ),
        "unwitnessed": (
            b"from pelicanbench.example import Value\n"
            b"def test_value():\n    assert Value(1).number == 99\n"
        ),
        "timeout": (
            b"import time\nfrom pelicanbench.example import Value\n"
            b"def test_value():\n    time.sleep(10)\n    assert Value(1).result == 2\n"
        ),
    }
    actual = campaign["run_trial"](
        inputs | {"tests/test_example.py": tests[failure]},
        plugin,
        case,
        source=source,
        retained=tmp_path / failure,
        workspace_parent=tmp_path,
        timeout=0.5 if failure == "timeout" else 10,
    )
    baseline = _trial()
    baseline["selected_tests"] = ["tests/test_example.py::test_value"]
    baseline["calls"][0]["nodeid"] = baseline["selected_tests"][0]
    assert campaign["classify"](baseline, actual) == (
        "timeout" if failure == "timeout" else "infrastructure-error"
    )
    assert (tmp_path / failure / "pytest.log").is_file()
    assert (tmp_path / failure / "trial.json").is_file()


@pytest.mark.parametrize("problem", ["hash", "traversal", "symlink", "duplicate-id"])
def test_invalid_campaign_inputs_fail_before_execution_or_output(
    campaign, miniature, tmp_path: Path, problem: str
) -> None:
    project, _, _, case, plan = miniature
    content = json.loads(plan.read_text())
    if problem == "hash":
        content["cases"][0]["source_sha256"] = "0" * 64
    elif problem == "traversal":
        content["cases"][0]["source"] = "src/pelicanbench/../../../outside.py"
    elif problem == "duplicate-id":
        content["cases"].append(content["cases"][0].copy())
    else:
        path = project / case["source"]
        outside = tmp_path / "outside.py"
        outside.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(outside)
    plan.write_text(json.dumps(content))
    output = tmp_path / "rejected-results"
    with pytest.raises(ValueError):
        campaign["run_campaign"](project, plan, output, tmp_path / "workspaces")
    assert not output.exists()


def test_duplicate_plan_json_keys_are_rejected(campaign, tmp_path: Path) -> None:
    path = tmp_path / "plan.json"
    path.write_text('{"schema_version":"1.0.0","schema_version":"1.0.0"}')
    with pytest.raises(ValueError, match="duplicate JSON key"):
        campaign["read_plan"](path)


def test_exhausted_campaign_budget_keeps_unattempted_cases(
    campaign, miniature, tmp_path: Path
) -> None:
    project, _, _, _, plan = miniature
    value = json.loads(plan.read_text())
    value["cases"].append(dict(value["cases"][0], id="later-case"))
    plan.write_text(json.dumps(value))
    output = tmp_path / "budget-results"
    receipt = campaign["run_campaign"](project, plan, output, tmp_path / "workspaces", budget=0.01)
    assert receipt["complete"] is False
    assert receipt["expectations_met"] is False
    assert receipt["counts"].get("killed", 0) == 0
    assert receipt["cases"][1]["status"] == "unattempted"
    assert json.loads((output / "receipt.json").read_text()) == receipt


def test_workflow_qualifies_entire_pr_and_receiving_push_without_every_docs_commit(
    root: Path, tmp_path: Path
) -> None:
    workflow = (root / ".github/workflows/mutation.yml").read_text()
    script = textwrap.dedent(
        workflow.split("id: campaign-scope\n", 1)[1]
        .split("run: |\n", 1)[1]
        .split("\n      -", 1)[0]
    )
    project = tmp_path / "git-fixture"
    project.mkdir()

    def git(*args: str) -> str:
        return subprocess.run(
            [
                "git",
                "-c",
                "user.name=Mutation fixture",
                "-c",
                "user.email=mutation-fixture@example.invalid",
                "-c",
                "commit.gpgsign=false",
                *args,
            ],
            cwd=project,
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout.strip()

    git("init", "-q")
    (project / "README.md").write_text("baseline\n")
    git("add", ".")
    git("commit", "-qm", "baseline")
    baseline = git("rev-parse", "HEAD")
    target = project / "tests/unit/test_scoring_range.py"
    target.parent.mkdir(parents=True)
    target.write_text("# analytical scorer regression\n")
    git("add", ".")
    git("commit", "-qm", "regression")
    regression = git("rev-parse", "HEAD")
    (project / "README.md").write_text("dated verification\n")
    git("add", ".")
    git("commit", "-qm", "evidence")
    evidence = git("rev-parse", "HEAD")
    scenarios = [
        ("pull_request", baseline, evidence, "true"),
        ("push", baseline, evidence, "true"),
        ("push", regression, evidence, "false"),
        ("pull_request", regression, evidence, "false"),
        ("workflow_dispatch", "", "", "false"),
    ]
    for index, (event, base, head, expected) in enumerate(scenarios):
        output = tmp_path / f"github-output-{index}"
        environment = os.environ | {
            "PB_EVENT": event,
            "PB_PR_BASE": base,
            "PB_PR_HEAD": head,
            "PB_PUSH_BASE": base,
            "PB_PUSH_HEAD": head,
            "GITHUB_OUTPUT": str(output),
        }
        result = subprocess.run(
            ["bash", "-c", script],
            cwd=project,
            env=environment,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result.returncode == 0, result.stderr
        assert output.read_text().strip() == f"required={expected}"
