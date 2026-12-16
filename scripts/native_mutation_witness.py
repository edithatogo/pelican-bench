"""Observe real native pytest calls; write only after pytest has finished cleanup."""

from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path
from types import CodeType
from typing import Any

import pytest

MAX_ITEMS = 20_000
MAX_MESSAGE = 8192


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _constant(value: Any) -> Any:
    if isinstance(value, CodeType):
        return ["code", code_fingerprint(value)]
    if isinstance(value, (tuple, frozenset)):
        items = [_constant(item) for item in value]
        if isinstance(value, frozenset):
            items.sort(key=lambda item: json.dumps(item, sort_keys=True))
        return [type(value).__name__, items]
    if isinstance(value, bytes):
        return ["bytes", value.hex()]
    if isinstance(value, slice):
        return ["slice", *(_constant(part) for part in (value.start, value.stop, value.step))]
    if isinstance(value, float):
        return ["float", value.hex()]
    if isinstance(value, complex):
        return ["complex", value.real.hex(), value.imag.hex()]
    if value is Ellipsis:
        return ["ellipsis"]
    if value is None or isinstance(value, (str, int, bool)):
        return [type(value).__name__, value]
    raise ValueError(f"unsupported generated code constant: {type(value).__name__}")


def code_fingerprint(code: CodeType) -> str:
    """Bind code fields without marshal's object-sharing/reference encoding."""
    identity = {
        name: getattr(code, name)
        for name in (
            "co_argcount",
            "co_posonlyargcount",
            "co_kwonlyargcount",
            "co_nlocals",
            "co_stacksize",
            "co_flags",
            "co_names",
            "co_varnames",
            "co_filename",
            "co_name",
            "co_qualname",
            "co_firstlineno",
            "co_freevars",
            "co_cellvars",
        )
    }
    for name in ("co_code", "co_linetable", "co_exceptiontable"):
        identity[name] = getattr(code, name).hex()
    identity["co_consts"] = [_constant(value) for value in code.co_consts]
    return sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode())


def _code_objects(code: CodeType):
    yield code
    for constant in code.co_consts:
        if isinstance(constant, CodeType):
            yield from _code_objects(constant)


def generated_target(workspace: Path, mutant: str, *, baseline: bool) -> dict[str, Any]:
    """Bind a generated function to its module bytes and compiled code identity."""
    module_name, _, function_name = mutant.rpartition(".")
    if baseline:
        function_name = function_name.rpartition("__mutmut_")[0] + "__mutmut_orig"
    module_path = workspace / "mutants/src" / module_name.replace(".", "/")
    candidates = [module_path.with_suffix(".py"), module_path / "__init__.py"]
    found = [path for path in candidates if path.is_file()]
    if len(found) != 1:
        raise ValueError(f"expected one generated module for {mutant}")
    path = found[0].resolve(strict=True)
    raw = path.read_bytes()
    tree = ast.parse(raw, filename=str(path))
    functions = [
        node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == function_name
    ]
    if len(functions) != 1:
        raise ValueError(f"expected one generated function for {mutant}")
    node = functions[0]
    codes = [
        code
        for code in _code_objects(compile(tree, str(path), "exec", dont_inherit=True))
        if code.co_name == function_name
    ]
    if len(codes) != 1:
        raise ValueError(f"expected one generated code object for {mutant}")
    body = ast.get_source_segment(raw.decode("utf-8"), node)
    if body is None:
        raise ValueError(f"cannot retain the generated function for {mutant}")
    return {
        "mutant": mutant,
        "module": module_name,
        "expected_path": str(path),
        "module_sha256": sha256(raw),
        "function": function_name,
        "qualname": codes[0].co_qualname,
        "function_sha256": sha256(body.encode("utf-8")),
        "code_sha256": code_fingerprint(codes[0]),
        "body": body,
    }


class NativeWitness:
    """A fresh observer for each pytest invocation, including forked children."""

    def __init__(self, targets: list[dict[str, Any]], mutant: str) -> None:
        self.targets = targets
        self.mutant = mutant
        self.calls: list[dict[str, Any]] = []
        self.selected_tests: list[str] = []
        self.selected_test_files: list[dict[str, str]] = []
        self.collection_errors: list[dict[str, Any]] = []
        self.non_call_failures: list[dict[str, Any]] = []
        self.warnings: list[dict[str, Any]] = []
        self.counts: dict[str, dict[str, int]] = {}
        self.observed_codes: dict[str, set[str]] = {target["mutant"]: set() for target in targets}
        self.exceptions: dict[str, str] = {}
        self.exitstatus: int | None = None
        self.truncated = False

    def _append(self, destination: list, value: Any) -> None:
        if len(destination) < MAX_ITEMS:
            destination.append(value)
        else:
            self.truncated = True

    def pytest_collection_finish(self, session) -> None:
        file_hashes = {}
        for item in session.items:
            self._append(self.selected_tests, item.nodeid)
            path = Path(item.path).resolve(strict=True)
            if path not in file_hashes:
                file_hashes[path] = sha256(path.read_bytes())
            self._append(
                self.selected_test_files,
                {"nodeid": item.nodeid, "path": str(path), "sha256": file_hashes[path]},
            )

    def pytest_collectreport(self, report) -> None:
        if report.failed:
            self._append(
                self.collection_errors,
                {"nodeid": report.nodeid, "failure": report.longreprtext[:MAX_MESSAGE]},
            )

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_call(self, item):
        counts = {target["mutant"]: 0 for target in self.targets}

        def profile(frame, event, _argument):
            if event != "call":
                return
            code = frame.f_code
            for target in self.targets:
                if (
                    code.co_filename == target["expected_path"]
                    and code.co_qualname == target["qualname"]
                ):
                    key = target["mutant"]
                    counts[key] += 1
                    self.observed_codes[key].add(code_fingerprint(code))

        previous = sys.getprofile()
        sys.setprofile(profile)
        try:
            yield
        finally:
            sys.setprofile(previous)
            self.counts[item.nodeid] = counts

    def pytest_runtest_makereport(self, item, call) -> None:
        if call.when == "call" and call.excinfo is not None:
            self.exceptions[item.nodeid] = call.excinfo.typename

    def pytest_runtest_logreport(self, report) -> None:
        if report.when == "call":
            counts = self.counts.get(report.nodeid, {})
            value = {
                "nodeid": report.nodeid,
                "outcome": report.outcome,
                "target_calls": sum(counts.values()),
                "target_calls_by_mutant": counts,
            }
            if report.failed:
                value.update(
                    exception_type=self.exceptions.get(report.nodeid),
                    failure=report.longreprtext[:MAX_MESSAGE],
                )
            self._append(self.calls, value)
        elif report.failed:
            self._append(
                self.non_call_failures,
                {
                    "nodeid": report.nodeid,
                    "phase": report.when,
                    "failure": report.longreprtext[:MAX_MESSAGE],
                },
            )

    def pytest_warning_recorded(self, warning_message, when, nodeid, location) -> None:
        self._append(
            self.warnings,
            {
                "category": warning_message.category.__name__,
                "message": str(warning_message.message)[:MAX_MESSAGE],
                "when": when,
                "nodeid": nodeid,
                "location": list(location) if location is not None else None,
            },
        )

    def pytest_sessionfinish(self, session, exitstatus) -> None:
        self.exitstatus = int(exitstatus)

    def finish(self, returned: int | None, raised: BaseException | None) -> dict[str, Any]:
        """Called outside pytest.main, after its final cleanup returned or raised."""
        targets = []
        for specification in self.targets:
            target = {key: value for key, value in specification.items() if key != "body"}
            module = sys.modules.get(target["module"])
            imported = getattr(module, "__file__", None)
            path = Path(target["expected_path"])
            observed = sorted(self.observed_codes[target["mutant"]])
            target.update(
                imported_path=imported,
                import_verified=bool(imported and Path(imported).resolve() == path),
                module_unchanged=path.is_file()
                and sha256(path.read_bytes()) == target["module_sha256"],
                observed_code_sha256=observed,
                generated_function_verified=observed == [target["code_sha256"]],
            )
            targets.append(target)
        return {
            "schema_version": "1.0.0",
            "kind": "native-pytest-call-witness",
            "mutant": self.mutant,
            "finished_after_pytest": True,
            "pytest_exitstatus": self.exitstatus,
            "returned_exit_code": returned,
            "raised": (
                {"type": type(raised).__name__, "message": str(raised)[:MAX_MESSAGE]}
                if raised is not None
                else None
            ),
            "selected_tests": self.selected_tests,
            "selected_test_files": self.selected_test_files,
            "calls": self.calls,
            "non_call_failures": self.non_call_failures,
            "collection_errors": self.collection_errors,
            "warnings": self.warnings,
            "truncated": self.truncated,
            "targets": targets,
            "import_verified": all(target["import_verified"] for target in targets),
            "generated_function_verified": all(
                target["generated_function_verified"] and target["module_unchanged"]
                for target in targets
            ),
        }


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
