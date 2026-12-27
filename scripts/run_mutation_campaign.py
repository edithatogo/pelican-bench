#!/usr/bin/env python3
"""Stage tracked inputs, then run the lock-pinned mutmut campaign unchanged."""

from __future__ import annotations

import argparse
import importlib
import os
import re
import shutil
import subprocess  # nosec B404
import tomllib
from pathlib import Path


def prepare_workspace(root: Path, destination: Path) -> int:
    """Copy tracked regular files into a new project and its mutation input tree."""
    root = root.resolve(strict=True)
    destination = destination.resolve()
    if root == destination or root.is_relative_to(destination):
        raise ValueError("mutation workspace must not contain the source checkout")
    inventory = subprocess.run(  # nosec B603 B607: fixed Git inventory command
        ["git", "-c", "core.fsmonitor=false", "ls-files", "--stage", "--recurse-submodules", "-z"],
        cwd=root,
        capture_output=True,
        check=True,
        timeout=30,
    ).stdout
    files: list[Path] = []
    for record in inventory.split(b"\0"):
        if not record:
            continue
        metadata, raw_path = record.split(b"\t", 1)
        mode, _, stage = metadata.split()
        relative = Path(os.fsdecode(raw_path))
        if (
            mode not in {b"100644", b"100755"}
            or stage != b"0"
            or relative.is_absolute()
            or ".." in relative.parts
            or ".git" in relative.parts
        ):
            raise ValueError(f"mutation input must be a resolved tracked regular file: {relative}")
        source = root / relative
        if not source.is_file() or source.resolve() != source:
            raise ValueError(f"mutation input is missing or is a symlink: {relative}")
        if source.is_relative_to(destination):
            raise ValueError("mutation workspace must not contain a tracked input")
        files.append(relative)
    if not files:
        raise ValueError("mutation workspace requires a nonempty tracked inventory")
    index = subprocess.run(  # nosec B603 B607: preserve the source index, including gitlinks
        ["git", "-c", "core.fsmonitor=false", "ls-files", "--stage", "-z"],
        cwd=root,
        capture_output=True,
        check=True,
        timeout=30,
    ).stdout
    destination.mkdir(parents=True, exist_ok=False)
    # Provenance tests need the actual HEAD even outside the source checkout.
    # Own the metadata and objects; copy no source configuration or hooks, and
    # preserve staged changes without inventing a commit for the copied bytes.
    for arguments, standard_input in (
        (
            (
                "clone",
                "--quiet",
                "--no-checkout",
                "--no-hardlinks",
                "--local",
                "--dissociate",
                "--template=",
                str(root),
                str(destination),
            ),
            None,
        ),
        (("remote", "remove", "origin"), None),
        (("update-index", "-z", "--index-info"), index),
    ):
        subprocess.run(  # nosec B603 B607: fixed local Git operations, no remote credentials
            ["git", "-c", "core.fsmonitor=false", *arguments],
            cwd=destination,
            input=standard_input,
            capture_output=True,
            check=True,
            timeout=30,
        )
    for relative in files:
        for prefix in (destination, destination / "mutants"):
            target = prefix / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / relative, target)
    return len(files)


def selected_mutation_paths(paths: list[str], names: list[str]) -> list[str]:
    """Avoid instrumenting unrelated modules when every target is exact and configured."""
    if not names or any(re.search(r"[*?\[]", value) for value in paths + names):
        return paths
    modules = {
        path: path.removeprefix("src/")
        .removesuffix(".py")
        .replace("/", ".")
        .removesuffix(".__init__")
        for path in paths
    }
    requested = {name.rpartition(".")[0] for name in names}
    if not requested.issubset(modules.values()):
        return paths
    return [path for path in paths if modules[path] in requested]


def main() -> None:
    """Keep native mutmut selection and reporting, with a clean input workspace."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, default=Path("artifacts/mutmut-workspace"))
    parser.add_argument("--max-children", type=int)
    parser.add_argument("mutant_names", nargs="*")
    arguments = parser.parse_args()
    if arguments.max_children is not None and arguments.max_children < 1:
        parser.error("--max-children must be positive")
    destination = arguments.output.resolve()
    count = prepare_workspace(arguments.root, destination)
    print(f"Staged {count} tracked files in {destination}", flush=True)
    os.chdir(destination)

    # The pinned mutmut covered-line reader requests absolute filenames. Derive
    # its configuration without changing the canonical cross-platform coverage
    # settings, source filters, branch collection or report thresholds.
    configuration_text = (destination / "pyproject.toml").read_text(encoding="utf-8")
    project = tomllib.loads(configuration_text)
    if project.get("tool", {}).get("coverage", {}).get("run", {}).get("relative_files"):
        before, header, after = configuration_text.partition("[tool.coverage.run]")
        section, following_header, remainder = after.partition("\n[")
        absolute_section, count = re.subn(
            r"(?m)^(\s*relative_files\s*=\s*)true\b", r"\g<1>false", section
        )
        if not header or count != 1:
            raise ValueError("cannot derive absolute-path coverage configuration")
        coverage_path = destination / "mutation-coverage.toml"
        coverage_path.write_text(
            before + header + absolute_section + following_header + remainder, encoding="utf-8"
        )
        os.environ["COVERAGE_RCFILE"] = str(coverage_path)

    # mutmut 3.7 unloads imports after covered-line collection. NumPy's extension
    # cannot be loaded twice in the same process, so retain the existing runtime
    # dependency before mutmut takes its module snapshot.
    importlib.import_module("numpy")
    configuration = importlib.import_module("mutmut.configuration").Config.get()
    configuration.only_mutate = selected_mutation_paths(
        configuration.only_mutate, arguments.mutant_names
    )
    # The same tests inspect canonical artifact/lock bytes in this clean snapshot.
    # Native mutmut still puts mutants/src first on sys.path for behavioral imports.
    configuration.pytest_add_cli_args_test_selection = [
        str(destination / item) for item in configuration.pytest_add_cli_args_test_selection
    ]
    configuration.pytest_add_cli_args.extend(
        ("--rootdir", str(destination), "-o", f"pythonpath={destination / 'mutants/src'}")
    )
    cli = importlib.import_module("mutmut.__main__").cli
    native_arguments = ["run", *arguments.mutant_names]
    if arguments.max_children is not None:
        native_arguments.extend(("--max-children", str(arguments.max_children)))
    cli.main(args=native_arguments, prog_name="mutmut", standalone_mode=False)


if __name__ == "__main__":
    main()
