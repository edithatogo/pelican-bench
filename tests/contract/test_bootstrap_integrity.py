"""The installer must reject changed bytes before importing downloaded code."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tarfile
import venv
import zipfile
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract
ROOT = Path(__file__).resolve().parents[2]
REQUIREMENTS = "tooling/uv-bootstrap-requirements.txt"
FROZEN_WORKFLOWS = {"local-cpu-canary.yml", "model-qualification.yml"}


def installer_arguments() -> list[str]:
    for line in (ROOT / ".github/workflows/ci.yml").read_text().splitlines():
        if "python -m pip install" in line:
            command = line.partition("run: ")[2] if "run: " in line else line
            return shlex.split(command)[1:]
    raise AssertionError("CI has no uv installer to exercise")


def test_workflow_bootstrap_requires_reviewed_wheels_and_observes_lock_changes():
    callers = 0
    protocol = json.loads((ROOT / "benchmark/protocol/v1-study-lock.json").read_text())
    frozen_hashes = {entry["path"]: entry["sha256"] for entry in protocol["files"]}
    for path in (ROOT / ".github/workflows").glob("*.yml"):
        text = path.read_text()
        if path.name in FROZEN_WORKFLOWS:
            assert frozen_hashes[path.relative_to(ROOT).as_posix()] == (
                "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
            )
            continue
        for line in text.splitlines():
            if "python -m pip install" not in line:
                continue
            callers += 1
            command = shlex.split(line.partition("run: ")[2] if "run: " in line else line)
            assert {
                "--require-hashes",
                "--only-binary=:all:",
                "--no-deps",
                "--force-reinstall",
            } <= set(command), path
            assert command[command.index("--requirement") + 1] == REQUIREMENTS, path
            assert command[command.index("--index-url") + 1] == "https://pypi.org/simple", path
        if REQUIREMENTS in text and "    paths:" in text:
            triggers = text.partition("\npermissions:")[0]
            assert triggers.count(REQUIREMENTS) == triggers.count("    paths:"), path
    assert callers > 0
    requirements = (ROOT / REQUIREMENTS).read_text()
    assert re.findall(r"^uv==([\d.]+)", requirements, re.MULTILINE) == ["0.13.15"]
    hashes = re.findall(r"--hash=sha256:([0-9a-f]{64})", requirements)
    assert len(hashes) == len(set(hashes)) == 18


@pytest.fixture(scope="module")
def pip_python(tmp_path_factory):
    root = tmp_path_factory.mktemp("offline-bootstrap-pip")
    venv.EnvBuilder(with_pip=True).create(root)
    return root / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


@pytest.mark.parametrize(
    "case", ["reviewed", "wrong-hash", "tampered-wheel", "unhashed", "source-only"]
)
def test_actual_pip_enforces_bootstrap_bytes(pip_python, tmp_path, case):
    wheels = tmp_path / "packages"
    wheels.mkdir()
    wheel = wheels / "bootstrap_probe-1.0-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("bootstrap_probe.py", 'VALUE = "reviewed"\n')
        archive.writestr(
            "bootstrap_probe-1.0.dist-info/METADATA",
            "Metadata-Version: 2.1\nName: bootstrap-probe\nVersion: 1.0\n",
        )
        archive.writestr(
            "bootstrap_probe-1.0.dist-info/WHEEL",
            "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
        )
        archive.writestr("bootstrap_probe-1.0.dist-info/RECORD", "")
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    if case == "wrong-hash":
        digest = "0" * 64
    elif case == "tampered-wheel":
        with zipfile.ZipFile(wheel, "a") as archive:
            archive.writestr("unreviewed.py", 'raise RuntimeError("unreviewed")\n')
    elif case == "source-only":
        wheel.unlink()
        source = tmp_path / "bootstrap_probe-1.0"
        source.mkdir()
        (source / "setup.py").write_text(
            "from pathlib import Path\n"
            f"Path({str(tmp_path / 'source-executed')!r}).write_text('executed')\n"
            'raise RuntimeError("source build must never execute")\n'
        )
        distribution = wheels / "bootstrap_probe-1.0.tar.gz"
        with tarfile.open(distribution, "w:gz") as archive:
            archive.add(source, arcname=source.name)
        digest = hashlib.sha256(distribution.read_bytes()).hexdigest()
    requirement = "bootstrap-probe==1.0"
    if case != "unhashed":
        requirement += f" --hash=sha256:{digest}"
    requirements = tmp_path / "requirements.txt"
    requirements.write_text(requirement + "\n")
    target = tmp_path / "installed"
    arguments = installer_arguments()
    arguments[arguments.index("--requirement") + 1] = str(requirements)
    result = subprocess.run(
        [
            str(pip_python),
            *arguments,
            "--no-index",
            "--find-links",
            str(wheels),
            "--target",
            str(target),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        env=os.environ | {"PIP_CONFIG_FILE": os.devnull, "PIP_DISABLE_PIP_VERSION_CHECK": "1"},
    )
    assert (result.returncode == 0) is (case == "reviewed"), result.stdout + result.stderr
    if case == "reviewed":
        assert (target / "bootstrap_probe.py").read_text() == 'VALUE = "reviewed"\n'
        assert not (target / "unreviewed.py").exists()
    else:
        assert not (target / "bootstrap_probe.py").exists()
        assert "ERROR:" in result.stderr
    assert not (tmp_path / "source-executed").exists()


@pytest.fixture
def copied_adapter(tmp_path):
    """Copy the same source layout used by the transport-neutral image."""
    source = tmp_path / "src/pelicanbench"
    source.mkdir(parents=True)
    for name in ["__init__.py", "canvas.py", "environments.py", "io.py", "models.py"]:
        (source / name).write_bytes((ROOT / "src/pelicanbench" / name).read_bytes())
    for name in ["app.py", "smoke.py"]:
        (tmp_path / name).write_bytes((ROOT / "envs/pelican-canvas-openenv" / name).read_bytes())
    for name in ["pyproject.toml", "uv.lock"]:
        (tmp_path / name).write_bytes((ROOT / name).read_bytes())
    return tmp_path


def test_copied_adapter_works_without_installed_project_metadata(copied_adapter):
    """The source-only image must not fabricate or depend on a distribution version."""
    program = """
import importlib.metadata
from pathlib import Path

original_version = importlib.metadata.version
requested_project_versions = []
def without_project_metadata(name):
    if name == "pelicanbench":
        requested_project_versions.append(name)
        raise importlib.metadata.PackageNotFoundError(name)
    return original_version(name)
importlib.metadata.version = without_project_metadata

import pelicanbench
import smoke
assert Path(pelicanbench.__file__).resolve().is_relative_to(Path.cwd() / "src")
smoke.verify_behavior()
assert requested_project_versions == []
try:
    pelicanbench.__version__
except importlib.metadata.PackageNotFoundError:
    pass
else:
    raise AssertionError("a source copy must not invent an installed version")
assert requested_project_versions == ["pelicanbench"]
"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", program],
        cwd=copied_adapter,
        capture_output=True,
        text=True,
        timeout=20,
        env=os.environ | {"PYTHONPATH": str(copied_adapter / "src")},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


@pytest.mark.parametrize("drop_added_element", [False, True])
def test_adapter_smoke_requires_an_actual_edit_from_copied_source(
    copied_adapter, drop_added_element
):
    """Host behavior checks work under UID0 and do not emit a container receipt."""
    if drop_added_element:
        canvas = copied_adapter / "src/pelicanbench/canvas.py"
        original = canvas.read_text()
        assignment = 'self.elements[element_id] = self._sanitize_element(action["element"])'
        assert original.count(assignment) == 1
        canvas.write_text(original.replace(assignment, 'self._sanitize_element(action["element"])'))
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            "import smoke; smoke.os.getuid = lambda: 0; smoke.verify_behavior()",
        ],
        cwd=copied_adapter,
        capture_output=True,
        text=True,
        timeout=20,
        env=os.environ | {"PYTHONPATH": str(copied_adapter / "src")},
    )
    assert result.stdout == ""
    if drop_added_element:
        assert result.returncode != 0
        assert "AssertionError" in result.stderr
        return
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("simulated_uid", [0, 1000])
def test_adapter_entrypoint_checks_simulated_uid_before_behavior(copied_adapter, simulated_uid):
    """Simulate policy branches; this does not qualify actual container isolation."""
    marker = copied_adapter / "behavior-started"
    program = (
        "import smoke\n"
        "from pathlib import Path\n"
        f"smoke.os.getuid = lambda: {simulated_uid}\n"
        "original = smoke.verify_behavior\n"
        "def tracked_behavior():\n"
        "    Path('behavior-started').touch()\n"
        "    original()\n"
        "smoke.verify_behavior = tracked_behavior\n"
        "smoke.main()\n"
    )
    # The root guard must remain effective even when Python removes assertions.
    flags = ["-O"] if simulated_uid == 0 else []
    result = subprocess.run(
        [sys.executable, "-B", *flags, "-c", program],
        cwd=copied_adapter,
        capture_output=True,
        text=True,
        timeout=20,
        env=os.environ | {"PYTHONPATH": str(copied_adapter / "src")},
    )
    if simulated_uid == 0:
        assert result.returncode != 0 and result.stdout == ""
        assert (
            "PermissionError: adapter container smoke requires a non-root process" in result.stderr
        )
        assert not marker.exists()
        return
    assert result.returncode == 0, result.stderr
    assert marker.is_file()
    receipt = json.loads(result.stdout)
    assert receipt["uid"] == simulated_uid
    assert receipt["passed"] is True
    assert receipt["source_sha256"]["uv.lock"] == (
        "sha256:" + hashlib.sha256((ROOT / "uv.lock").read_bytes()).hexdigest()
    )


def test_adapter_bases_are_immutable_and_do_not_use_an_unlocked_install():
    dockerfile = (ROOT / "envs/pelican-canvas-openenv/Dockerfile").read_text()
    bases = [line for line in dockerfile.splitlines() if line.startswith("FROM ")]
    assert len(bases) == 2
    assert all(re.search(r"@sha256:[0-9a-f]{64}(?: AS \w+)?$", line) for line in bases)
    resolver_version = re.search(r"^uv==([\d.]+)", (ROOT / REQUIREMENTS).read_text(), re.MULTILINE)[
        1
    ]
    assert f"ghcr.io/astral-sh/uv:{resolver_version}@sha256:" in bases[0]
    assert "ARG PYTHON_IMAGE" not in dockerfile
    assert "uv export --locked" in dockerfile
    assert "uv pip install --system --require-hashes --only-binary=:all:" in dockerfile
    assert "pip install --no-cache-dir ." not in dockerfile


def test_installed_wheel_qualification_keeps_locked_editable_preparation():
    """Offline version qualification needs the actual editable backend cached first."""
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    job = workflow.partition("\n  installed-wheel:\n")[2].partition("\n  ontology-shacl:\n")[0]
    assert "fetch-depth: 0" in job
    stages = [
        "--requirement " + REQUIREMENTS,
        "uv sync --locked --no-dev --python 3.14",
        "uv build --wheel --out-dir dist",
        "bash scripts/check_installed_wheel.sh dist/*.whl",
        "python scripts/qualify_python_version.py --output",
    ]
    positions = [job.index(stage) for stage in stages]
    assert positions == sorted(positions)


def test_deployment_resolver_agrees_with_bootstrap_and_recorded_image():
    version = re.search(r"^uv==([\d.]+)", (ROOT / REQUIREMENTS).read_text(), re.MULTILINE)[1]
    builder = ast.parse((ROOT / "hf/openenv/build_deployment.py").read_text())
    guard = next(
        node.value
        for node in builder.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "UV_VERSION" for target in node.targets
        )
    )
    assert ast.literal_eval(guard) == version
    pins = json.loads((ROOT / "hf/openenv/deployment/container-pins.json").read_text())
    resolvers = [image for image in pins["images"] if image["repository"] == "astral-sh/uv"]
    assert len(resolvers) == 1
    resolver = resolvers[0]
    assert resolver["registry"] == "ghcr.io"
    assert resolver["platform"] == "linux/amd64"
    assert resolver["tag_at_pin"] == version
    expected = (
        f"FROM --platform=linux/amd64 ghcr.io/astral-sh/uv:{version}"
        f"@{resolver['manifest_digest']} AS resolver"
    )
    for name in ["envs/pelican-canvas-openenv/Dockerfile", "hf/openenv/deployment/Dockerfile"]:
        assert expected in (ROOT / name).read_text().splitlines()


@pytest.mark.parametrize(
    "mode", ["local", "installer-failure", "branch-mismatch", "remote-mismatch"]
)
def test_local_bootstrap_preserves_git_identity_and_stops_after_installer_failure(tmp_path, mode):
    project = tmp_path / "checkout"
    project.mkdir()
    script = project / "BOOTSTRAP_LOCAL.sh"
    script.write_bytes((ROOT / "BOOTSTRAP_LOCAL.sh").read_bytes())
    (project / "tooling").mkdir()
    (project / REQUIREMENTS).write_bytes((ROOT / REQUIREMENTS).read_bytes())
    subprocess.run(
        ["git", "init", "--quiet", "--initial-branch=retained-branch", str(project)], check=True
    )
    subprocess.run(
        [
            "git",
            "-C",
            str(project),
            "remote",
            "add",
            "origin",
            "https://example.invalid/retained.git",
        ],
        check=True,
    )
    original_head = (project / ".git/HEAD").read_bytes()
    original_config = (project / ".git/config").read_bytes()
    log = tmp_path / "commands.txt"
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    fake_python = fake_bin / "python3"
    programs = {
        "python": (
            '#!/usr/bin/env bash\nprintf "pip:%s\\n" "$*" >> "$PB_TEST_LOG"\n'
            'exit "$PB_TEST_INSTALL_EXIT"\n'
        ),
        "uv": (
            '#!/usr/bin/env bash\nprintf "uv:%s\\n" "$*" >> "$PB_TEST_LOG"\n'
            'mkdir -p .venv/bin\nprintf "export PB_TEST_ACTIVATED=1\\n" > .venv/bin/activate\n'
        ),
    }
    fake_python.write_text(
        f"#!{sys.executable}\n"
        "import pathlib, sys\n"
        "assert sys.argv[1:3] == ['-m', 'venv']\n"
        "bin_path = pathlib.Path(sys.argv[3]) / 'bin'\n"
        "bin_path.mkdir()\n"
        f"programs = {programs!r}\n"
        "for name, text in programs.items():\n"
        " target = bin_path / name\n"
        " target.write_text(text)\n"
        " target.chmod(0o755)\n"
    )
    fake_python.chmod(0o755)
    (project / "scripts").mkdir()
    harness = project / "scripts/harness.sh"
    harness.write_text(
        '#!/usr/bin/env bash\nset -euo pipefail\n[[ "$PB_TEST_ACTIVATED" == 1 ]]\n'
        'printf "harness\\n" >> "$PB_TEST_LOG"\n'
    )
    harness.chmod(0o755)
    temporary = tmp_path / "temporary"
    temporary.mkdir()
    result = subprocess.run(
        ["bash", str(script)],
        capture_output=True,
        text=True,
        timeout=20,
        env=os.environ
        | {
            "PATH": str(fake_bin) + os.pathsep + os.environ["PATH"],
            "TMPDIR": str(temporary),
            "PB_TEST_LOG": str(log),
            "PB_TEST_INSTALL_EXIT": "42" if mode == "installer-failure" else "0",
            "PELICANBENCH_APPLY_REMOTE": "1" if "mismatch" in mode else "0",
            "PELICANBENCH_BRANCH": "retained-branch" if mode == "remote-mismatch" else "main",
            "PELICANBENCH_REMOTE_URL": "https://example.invalid/changed.git",
            "PELICANBENCH_SYNC_ISSUES": "0",
            "PELICANBENCH_PUBLISH_HF": "0",
        },
    )
    assert (result.returncode == 0) is (mode == "local"), result.stdout + result.stderr
    assert (project / ".git/HEAD").read_bytes() == original_head
    assert (project / ".git/config").read_bytes() == original_config
    commands = log.read_text()
    assert "--require-hashes --only-binary=:all:" in commands
    if mode == "installer-failure":
        assert result.returncode == 42
        assert "uv:" not in commands and "harness" not in commands
    else:
        assert "uv:sync --locked --all-extras --dev --python 3.14" in commands
        assert "harness" in commands
    assert list(temporary.iterdir()) == []
