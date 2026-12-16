#!/usr/bin/env python3
"""Qualify tag-derived versions with actual builds and isolated installations.

Only a temporary fixture repository receives commits/tags. Dependency operations
use the existing uv cache offline and every runtime installation uses uv.lock.
Run after the normal locked installation and initial installed-wheel check have
populated that cache. This is E2 engineering evidence, not release publication.
"""

from __future__ import annotations

import argparse
import email.parser
import email.policy
import hashlib
import json
import os
import shutil

# Qualification executes the reviewed local toolchain with argument lists, never a shell.
import subprocess  # nosec B404
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_TAG = "v9.8.7-alpha.2"
FIXTURE_VERSION = "9.8.7a2"


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()


def execute(
    label: str,
    arguments: list[str],
    directory: Path,
    environment: dict[str, str],
    steps: list[dict[str, Any]],
    *,
    succeeds: bool = True,
) -> str:
    completed = subprocess.run(  # nosec B603
        arguments,
        cwd=directory,
        env=environment,
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    steps.append(
        {
            "check": label,
            "returncode": completed.returncode,
            "expected_success": succeeds,
            "stdout": completed.stdout[-8000:],
            "stderr": completed.stderr[-8000:],
        }
    )
    print(json.dumps({"check": label, "returncode": completed.returncode}), flush=True)
    if (completed.returncode == 0) != succeeds:
        raise RuntimeError(f"{label} failed its expected outcome: {completed.stderr[-4000:]}")
    return completed.stdout.strip()


def wheel_version(path: Path) -> str:
    with zipfile.ZipFile(path) as wheel:
        names = [name for name in wheel.namelist() if name.endswith(".dist-info/METADATA")]
        if len(names) != 1:
            raise ValueError("built wheel must contain one distribution metadata document")
        metadata = email.parser.BytesParser(policy=email.policy.default).parsebytes(
            wheel.read(names[0])
        )
    if metadata.get_all("Name") != ["pelicanbench"]:
        raise ValueError("qualification wheel is not PelicanBench")
    values = metadata.get_all("Version")
    if values is None or len(values) != 1:
        raise ValueError("qualification wheel must have exactly one version")
    return str(values[0])


def require(value: bool, message: str) -> None:
    if not value:
        raise ValueError(message)


def isolated_environment(work: Path) -> dict[str, str]:
    """Remove inherited Git routing/configuration before any fixture command runs."""
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("SETUPTOOLS_SCM_", "GIT_"))
        and key not in {"PYTHONPATH", "VIRTUAL_ENV"}
    }
    environment.update(
        {
            "UV_OFFLINE": "true",
            "UV_PYTHON_DOWNLOADS": "never",
            "UV_PROJECT_ENVIRONMENT": str(work / "editable-env"),
            "SOURCE_DATE_EPOCH": "1785628800",
            "NO_COLOR": "1",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_SYSTEM": os.devnull,
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_AUTHOR_NAME": "Version qualification",
            "GIT_COMMITTER_NAME": "Version qualification",
            "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
            "GIT_AUTHOR_DATE": "1785628800 +0000",
            "GIT_COMMITTER_DATE": "1785628800 +0000",
        }
    )
    return environment


def fixture_git(
    fixture: Path, arguments: list[str], environment: dict[str, str], steps: list[dict[str, Any]]
) -> str:
    """Check the actual worktree and common Git directory before fixture writes."""
    fixture = fixture.resolve()
    require(fixture != ROOT.resolve(), "fixture Git writes must not target the actual repository")
    prefix = [
        "git",
        "-c",
        "core.hooksPath=" + os.devnull,
        "-c",
        "commit.gpgsign=false",
        "-c",
        "tag.gpgsign=false",
    ]
    if arguments[0] in {"add", "commit", "tag"}:
        for option, expected in (
            ("--show-toplevel", fixture),
            ("--git-common-dir", fixture / ".git"),
            ("--absolute-git-dir", fixture / ".git"),
        ):
            value = execute(
                "verify fixture " + option,
                [*prefix, "rev-parse", "--path-format=absolute", option],
                fixture,
                environment,
                steps,
            )
            require(Path(value).resolve() == expected, "fixture Git identity escapes its directory")
    return execute(
        "fixture git " + arguments[0], [*prefix, *arguments], fixture, environment, steps
    )


def qualify(work: Path, output: Path, receipt: dict[str, Any]) -> None:
    uv = shutil.which("uv")
    if uv is None:
        raise ValueError("qualification requires the reviewed uv executable")
    fixture = work / "source"
    fixture.mkdir()
    copied = [
        "pyproject.toml",
        "uv.lock",
        "README.md",
        "LICENSE",
        ".gitignore",
        "CITATION.cff",
        "codemeta.json",
        "benchmark/fixtures/svg/pelican-bicycle-valid.svg",
    ]
    copied.extend(
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "src").rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    )
    for relative in copied:
        target = fixture / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, target)
    receipt["source_files"] = {name: digest(fixture / name) for name in sorted(copied)}
    for name in (
        "scripts/check_release_inputs.py",
        "scripts/check_installed_wheel.sh",
        "scripts/qualify_python_version.py",
    ):
        receipt["source_files"][name] = digest(ROOT / name)
    steps = receipt["steps"]
    environment = isolated_environment(work)

    def run(label: str, args: list[str], cwd: Path = fixture, *, succeeds: bool = True) -> str:
        return execute(label, args, cwd, environment, steps, succeeds=succeeds)

    def git(*args: str) -> str:
        return fixture_git(fixture, list(args), environment, steps)

    def build(source: Path, name: str, *, sdist: bool = False, succeeds: bool = True) -> Path:
        destination = work / name
        arguments = [
            uv,
            "build",
            "--offline",
            "--python",
            sys.executable,
            "--wheel",
            "--out-dir",
            str(destination),
        ]
        if sdist:
            arguments.append("--sdist")
        run(name, arguments, source, succeeds=succeeds)
        wheels = list(destination.glob("*.whl"))
        require(len(wheels) == (1 if succeeds else 0), f"{name}: unexpected wheel inventory")
        return wheels[0] if succeeds else destination

    helper = [sys.executable, "-I", "-S", str(ROOT / "scripts/check_release_inputs.py")]
    installed = ["bash", str(ROOT / "scripts/check_installed_wheel.sh")]
    lock_digest = digest(fixture / "uv.lock")

    def sync() -> str:
        run(
            "locked editable sync",
            [uv, "sync", "--offline", "--locked", "--no-dev", "--python", sys.executable],
        )
        require(digest(fixture / "uv.lock") == lock_digest, "locked sync changed uv.lock")
        interpreter = work / "editable-env/bin/python"
        return run(
            "installed editable version",
            [
                str(interpreter),
                "-I",
                "-c",
                "import pelicanbench, importlib.metadata; "
                "assert pelicanbench.__version__ == importlib.metadata.version('pelicanbench'); "
                "print(pelicanbench.__version__)",
            ],
            work,
        )

    receipt["uv"] = run("tool version", [uv, "--version"])
    original_tags = run("record actual repository tags", ["git", "show-ref", "--tags"], ROOT)
    git("init", "--quiet", "--initial-branch=version-fixture")
    git("add", ".")
    git("commit", "--quiet", "-m", "isolated package fixture")
    git("tag", FIXTURE_TAG)
    tagged = build(fixture, "tagged", sdist=True)
    require(wheel_version(tagged) == FIXTURE_VERSION, "long alpha tag was not normalized correctly")
    run(
        "generate release metadata",
        [
            *helper,
            "metadata",
            "--root",
            str(fixture),
            "--tag",
            FIXTURE_TAG,
            "--output",
            str(tagged.parent),
        ],
    )
    run(
        "verify actual distributions",
        [
            *helper,
            "distributions",
            "--root",
            str(fixture),
            "--tag",
            FIXTURE_TAG,
            "--asset-directory",
            str(tagged.parent),
        ],
    )
    run("install exact tagged wheel", [*installed, str(tagged)], ROOT)
    require(sync() == FIXTURE_VERSION, "editable tag version differs from the wheel")

    sdists = list(tagged.parent.glob("*.tar.gz"))
    require(len(sdists) == 1, "tagged build must produce exactly one source distribution")
    unpacked = work / "sdist-source"
    with tarfile.open(sdists[0], "r:gz") as archive:
        archive.extractall(unpacked, filter="data")
    rebuilt_source = unpacked / f"pelicanbench-{FIXTURE_VERSION}"
    require(not (rebuilt_source / ".git").exists(), "sdist rebuild must not have Git metadata")
    rebuilt = build(rebuilt_source, "rebuilt-from-sdist")
    require(wheel_version(rebuilt) == FIXTURE_VERSION, "sdist did not retain its original version")
    require(digest(rebuilt) == digest(tagged), "same-source sdist rebuild changed wheel bytes")
    run("install sdist-rebuilt wheel", [*installed, str(rebuilt)], ROOT)

    readme = fixture / "README.md"
    readme.write_text(readme.read_text() + "\nIsolated version qualification commit.\n")
    git("add", "README.md")
    git("commit", "--quiet", "-m", "untagged fixture change")
    development = sync()
    require(
        development.startswith("9.8.7a3.dev1+g"),
        "untagged commit must have a distinct development version",
    )
    dev_wheel = build(fixture, "development")
    require(
        wheel_version(dev_wheel) == development, "editable and wheel development versions differ"
    )
    run("install development wheel", [*installed, str(dev_wheel)], ROOT)

    shallow, inaccessible = work / "shallow", work / "inaccessible"
    for clone in (shallow, inaccessible):
        run(
            "create isolated shallow clone",
            ["git", "clone", "--quiet", "--depth", "1", fixture.as_uri(), str(clone)],
            work,
        )
    require(
        run("confirm shallow fixture", ["git", "rev-parse", "--is-shallow-repository"], shallow)
        == "true",
        "fixture is not shallow",
    )
    run(
        "reject shallow release preflight",
        [*helper, "versions", "--root", str(shallow), "--tag", FIXTURE_TAG],
        succeeds=False,
    )
    require(
        "complete Git history" in steps[-1]["stderr"], "shallow preflight failed for another reason"
    )
    shallow_wheel = build(shallow, "deepened-build")
    require(
        run("confirm complete history", ["git", "rev-parse", "--is-shallow-repository"], shallow)
        == "false",
        "build did not deepen shallow history",
    )
    require(
        wheel_version(shallow_wheel) == development, "shallow deepening changed the source version"
    )
    run(
        "make fixture origin inaccessible",
        ["git", "remote", "set-url", "origin", str(work / "missing-origin")],
        inaccessible,
    )
    build(inaccessible, "inaccessible-origin-rejected", succeeds=False)
    require(
        "fetch" in steps[-1]["stderr"] and "--unshallow" in steps[-1]["stderr"],
        "unavailable origin did not fail during history retrieval",
    )

    git("tag", "v9.8.7-alpha.3")
    require(sync() == "9.8.7a3", "new tag at the same commit did not refresh installed metadata")
    readme.write_text(readme.read_text() + "\nUncommitted qualification edit.\n")
    dirty_wheel = build(fixture, "dirty")
    dirty = wheel_version(dirty_wheel)
    require(
        ".dev0+g" in dirty and ".d" in dirty, "dirty source must retain development/dirty identity"
    )
    run(
        "reject dirty release preflight",
        [*helper, "versions", "--root", str(fixture), "--tag", "v9.8.7-alpha.3"],
        succeeds=False,
    )
    require(
        "clean source checkout" in steps[-1]["stderr"], "dirty preflight failed for another reason"
    )
    no_git = work / "unversioned-source"
    shutil.copytree(fixture, no_git, ignore=shutil.ignore_patterns(".git"))
    require(not (no_git / "PKG-INFO").exists(), "missing-Git fixture must not have sdist metadata")
    build(no_git, "missing-git-rejected", succeeds=False)
    require(
        "unable to detect version" in steps[-1]["stderr"],
        "unversioned source failed for another reason",
    )
    final_tags = run("verify actual repository tags unchanged", ["git", "show-ref", "--tags"], ROOT)
    require(final_tags == original_tags, "qualification changed the actual repository tags")

    retained = output.with_suffix("")
    retained.mkdir(parents=True, exist_ok=True)
    artifacts = []
    for path in (
        tagged,
        sdists[0],
        dev_wheel,
        dirty_wheel,
        tagged.parent / "CITATION.cff",
        tagged.parent / "codemeta.json",
    ):
        target = retained / path.name
        shutil.copy2(path, target)
        artifacts.append(
            {
                "path": target.relative_to(output.parent).as_posix(),
                "sha256": digest(target),
                "bytes": target.stat().st_size,
            }
        )
    receipt.update(
        {
            "status": "passed",
            "fixture_tag": FIXTURE_TAG,
            "versions": {
                "tagged": FIXTURE_VERSION,
                "development": development,
                "dirty": dirty,
                "retagged": "9.8.7a3",
            },
            "sdist_rebuild_wheel_identical": True,
            "lock_unchanged": digest(fixture / "uv.lock") == lock_digest,
            "shallow_deepened": True,
            "inaccessible_origin_rejected": True,
            "missing_git_rejected": True,
            "actual_repository_tags_modified": False,
            "actual_repository_tags_sha256": "sha256:"
            + hashlib.sha256(final_tags.encode()).hexdigest(),
            "artifacts": artifacts,
        }
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    receipt: dict[str, Any] = {
        "schema_version": "pelicanbench.python-versioning-qualification.v1",
        "status": "running",
        "evidence_level": "E2",
        "published_release": False,
        "actual_repository_tags_modified": None,
        "python": sys.version,
        "steps": [],
    }
    output.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    try:
        with tempfile.TemporaryDirectory(prefix="python-version-", dir=output.parent) as temporary:
            qualify(Path(temporary), output, receipt)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        receipt.update({"status": "failed", "error": str(error)})
    output.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": receipt["status"], "receipt": str(output)}))
    return 0 if receipt["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
