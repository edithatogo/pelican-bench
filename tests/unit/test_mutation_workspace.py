from __future__ import annotations

import importlib.util
import json
import os
import runpy
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


def _git(root: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-c", "core.fsmonitor=false", *arguments],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    ).stdout.strip()


@pytest.fixture
def prepare(root: Path):
    return runpy.run_path(str(root / "scripts/run_mutation_campaign.py"))["prepare_workspace"]


def test_exact_selection_limits_instrumentation_to_configured_modules(root: Path) -> None:
    select = runpy.run_path(str(root / "scripts/run_mutation_campaign.py"))[
        "selected_mutation_paths"
    ]
    paths = ["src/example/__init__.py", "src/example/svg.py", "src/example/adapters.py"]
    target = "example.adapters.xǁCallableAdapterǁgenerate__mutmut_2"
    assert select(paths, [target]) == [paths[2]]
    assert select(paths, [target, "example.x_value__mutmut_1"]) == [paths[0], paths[2]]
    assert select(paths, []) == paths
    assert select(paths, [target, "missing.x_value__mutmut_1"]) == paths
    assert select(paths, ["example.adapters.*"]) == paths
    patterns = [*paths, "src/extra/*"]
    assert select(patterns, [target]) == patterns


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    root.mkdir()
    _git(root, "init", "-q")
    for name, content in {
        "pyproject.toml": "[tool.mutmut]\nsource_paths = ['src/example']\n",
        "codecov.yml": "target: 90%\n",
        "scripts/check.py": "print('policy')\n",
        "docs/policy.md": "# Policy\n",
        ".github/styles/example.yml": "extends: existence\n",
        "src/example/__init__.py": "def value():\n    return 1\n",
        "tests/test_example.py": "def test_example():\n    assert True\n",
    }.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    _git(root, "add", ".")
    return root


def test_staging_includes_all_tracked_inputs_and_excludes_local_files(
    project: Path, tmp_path: Path, prepare
) -> None:
    for name in (
        ".env",
        "node_modules/private.js",
        "tests/__pycache__/cache.pyc",
        "src/private.py",
    ):
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("untracked-local-input", encoding="utf-8")
    # Mutations must act on the current tracked worktree bytes, not an old Git blob.
    (project / "codecov.yml").write_text("target: 91%\n", encoding="utf-8")
    destination = tmp_path / "workspace"
    assert prepare(project, destination) == 7
    tracked = set(_git(project, "ls-files").splitlines())
    for prefix in (destination, destination / "mutants"):
        for relative in tracked:
            assert (prefix / relative).read_bytes() == (project / relative).read_bytes()
    actual = {
        path.relative_to(destination).as_posix()
        for path in destination.rglob("*")
        if path.is_file() and ".git" not in path.relative_to(destination).parts
    }
    assert actual == tracked | {f"mutants/{path}" for path in tracked}
    (destination / "mutants/src/example/__init__.py").write_text("mutated", encoding="utf-8")
    assert (destination / "src/example/__init__.py").read_bytes() == (
        project / "src/example/__init__.py"
    ).read_bytes()


@pytest.mark.parametrize("linked_worktree", [False, True])
def test_staging_preserves_git_revision_and_dirty_index_without_shared_metadata(
    project: Path, tmp_path: Path, prepare, linked_worktree: bool
) -> None:
    _git(
        project,
        "-c",
        "user.name=Mutation fixture",
        "-c",
        "user.email=mutation@example.invalid",
        "commit",
        "-qm",
        "baseline",
    )
    if linked_worktree:
        linked = tmp_path / "linked"
        _git(project, "worktree", "add", "--detach", str(linked), "HEAD")
        project = linked
    _git(project, "config", "fixture.private", "do-not-copy")
    _git(project, "remote", "add", "origin", "https://example.invalid/local-fixture.git")
    (project / "codecov.yml").write_text("target: 91%\n", encoding="utf-8")
    _git(project, "add", "codecov.yml")
    (project / "codecov.yml").write_text("target: 92%\n", encoding="utf-8")
    added = project / "tests/added.py"
    added.write_text("# staged-only input\n", encoding="utf-8")
    _git(project, "add", "tests/added.py")
    revision = _git(project, "rev-parse", "HEAD")
    inventory = _git(project, "ls-files", "--stage")
    status = _git(project, "status", "--porcelain=v1", "--untracked-files=no")
    index = Path(_git(project, "rev-parse", "--path-format=absolute", "--git-path", "index"))
    original_index = index.read_bytes()

    destination = tmp_path / "workspace"
    assert prepare(project, destination) == 8
    assert _git(destination, "rev-parse", "HEAD") == revision
    assert _git(destination, "rev-parse", "--show-toplevel") == str(destination)
    assert _git(destination, "ls-files", "--stage") == inventory
    assert _git(destination, "status", "--porcelain=v1", "--untracked-files=no") == status
    assert _git(destination, "remote") == ""
    assert "fixture.private" not in _git(destination, "config", "--local", "--list")
    assert not (destination / ".git/objects/info/alternates").exists()
    assert not (destination / ".git/hooks").exists()
    assert (destination / "codecov.yml").read_bytes() == (project / "codecov.yml").read_bytes()
    _git(destination, "update-index", "--assume-unchanged", "codecov.yml")
    assert index.read_bytes() == original_index
    assert _git(project, "rev-parse", "HEAD") == revision


@pytest.mark.parametrize("problem", ["missing", "symlink", "unmerged"])
def test_invalid_tracked_input_fails_before_creating_workspace(
    project: Path, tmp_path: Path, prepare, problem: str
) -> None:
    path = project / "codecov.yml"
    if problem == "missing":
        path.unlink()
    elif problem == "symlink":
        path.unlink()
        path.symlink_to(project / "docs/policy.md")
    else:
        blob = _git(project, "hash-object", "codecov.yml")
        _git(project, "update-index", "--force-remove", "codecov.yml")
        subprocess.run(
            ["git", "update-index", "--index-info"],
            cwd=project,
            input=f"100644 {blob} 1\tcodecov.yml\n",
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        )
    destination = tmp_path / "workspace"
    with pytest.raises(ValueError, match=r"tracked regular file|missing or is a symlink"):
        prepare(project, destination)
    assert not destination.exists()


def test_existing_workspace_and_source_ancestors_are_never_replaced(
    project: Path, tmp_path: Path, prepare
) -> None:
    destination = tmp_path / "workspace"
    destination.mkdir()
    sentinel = destination / "previous-results.json"
    sentinel.write_text("retained", encoding="utf-8")
    with pytest.raises(FileExistsError):
        prepare(project, destination)
    assert sentinel.read_text(encoding="utf-8") == "retained"
    with pytest.raises(ValueError, match="must not contain the source checkout"):
        prepare(project, tmp_path)


def test_untracked_checkout_cannot_be_presented_as_a_mutation_workspace(
    tmp_path: Path, prepare
) -> None:
    root = tmp_path / "empty"
    root.mkdir()
    _git(root, "init", "-q")
    (root / "private.txt").write_text("untracked", encoding="utf-8")
    with pytest.raises(ValueError, match="nonempty tracked inventory"):
        prepare(root, tmp_path / "workspace")


def test_native_mutmut_tests_generated_code_and_retains_canonical_input_bytes(
    root: Path, project: Path, tmp_path: Path
) -> None:
    if importlib.util.find_spec("mutmut") is None:
        pytest.skip("requires the lock-pinned optional mutation extra")
    (project / "pyproject.toml").write_text(
        "[tool.pytest.ini_options]\npythonpath = ['src']\n"
        "[tool.coverage.run]\nrelative_files = true\nsource = ['example']\nbranch = true\n"
        "[tool.coverage.report]\nfail_under = 90\n"
        "[tool.mutmut]\nsource_paths = ['src/example']\n"
        "only_mutate = ['src/example/__init__.py']\n"
        "pytest_add_cli_args_test_selection = ['tests']\n"
        "mutate_only_covered_lines = true\n"
        "pytest_add_cli_args = ['-o', 'addopts=-q']\n",
        encoding="utf-8",
    )
    (project / "src/example/__init__.py").write_text(
        "def value(number):\n    return number + 1\n", encoding="utf-8"
    )
    (project / "tests/test_example.py").write_text(
        "from pathlib import Path\nimport example\nimport os\n"
        "def test_value_and_source_identity():\n"
        "    root = Path(__file__).resolve().parents[1]\n"
        "    assert Path(example.__file__).resolve() == root / 'mutants/src/example/__init__.py'\n"
        "    assert (root / 'src/example/__init__.py').read_text() == "
        "'def value(number):\\n    return number + 1\\n'\n"
        "    mutant = os.environ.get('MUTANT_UNDER_TEST', '')\n"
        "    if mutant.startswith('example.'):\n"
        "        with (root / 'executed-mutants.txt').open('a') as handle:\n"
        "            handle.write(mutant + '\\n')\n"
        "    assert example.value(5) == 6\n",
        encoding="utf-8",
    )
    destination = tmp_path / "workspace"
    environment = os.environ.copy()
    environment.pop("PYTHONPATH", None)
    result = subprocess.run(
        [
            sys.executable,
            str(root / "scripts/run_mutation_campaign.py"),
            "--root",
            str(project),
            "--output",
            str(destination),
            "--max-children",
            "1",
        ],
        cwd=project,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    canonical = tomllib.loads((destination / "pyproject.toml").read_text())
    derived = tomllib.loads((destination / "mutation-coverage.toml").read_text())
    assert canonical["tool"]["coverage"]["run"]["relative_files"] is True
    derived["tool"]["coverage"]["run"]["relative_files"] = True
    assert canonical == derived
    stats = json.loads((destination / "mutants/mutmut-stats.json").read_text())
    assert stats["tests_by_mangled_function_name"]
    metadata = json.loads((destination / "mutants/src/example/__init__.py.meta").read_text())
    outcomes = metadata["exit_code_by_key"]
    assert outcomes
    assert set(outcomes.values()) == {1}, outcomes
    executed = (destination / "executed-mutants.txt").read_text().splitlines()
    assert set(executed) == set(outcomes)
