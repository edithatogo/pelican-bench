#!/usr/bin/env python3
"""Verify retained hosted clean-clone evidence without network access or execution."""
from __future__ import annotations
import argparse
import ast
import hashlib
import io
import json
import math
import os
import re
import stat
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

REPOSITORY = "edithatogo/pelican-bench"
WORKFLOW = ".github/workflows/clean-clone.yml"
CONTRACTS = {
    WORKFLOW: "sha256:dc08cc796d78143c92908956935f4c0d6c6cb7ee17aad1f51b384887161aa620",
    "scripts/verify_clean_clone.sh": "sha256:eb02c2ae238cf15c32d041761972d8de4f106b0f9b01111154a0a2d7a2990444",
    "scripts/compare_clean_clones.py": "sha256:c04923e6ee077bfc0e8b1b0c0ec48272502cbf30539add63c86220947645b417",
    "scripts/install_reference_cairo.sh": "sha256:32a5e89e85db87477a483fbc4020b408f93d01227ff2d977adf667431f5c0974",
    "src/pelicanbench/release_packaging.py": "sha256:6a5444570c93e3bf1b8d8684c85de8923430da4befceea95d96de6eea4ac6b81",
    "src/pelicanbench/manifest.py": "sha256:e062c0e8e43f2408da091ddcabda2011f29857119185607a53bf258417dfd6e1",
    "src/pelicanbench/io.py": "sha256:39b1f7c0dad9765ba2b51c0f0253ff98008c3283e1e141c5e2f28a76c4ae6014",
}
SOURCE_PATHS = list(CONTRACTS) + [
    "scripts/run_test_matrix.py", "scripts/harness.sh",
    "pyproject.toml", "uv.lock", "tests/unit/test_quality_configuration.py",
]
ROLES = {
    "ubuntu": ("Clean clone (ubuntu-24.04)", "clean-clone-ubuntu-24.04", "Linux"),
    "macos": ("Clean clone (macos-15)", "clean-clone-macos-15", "macOS"),
    "comparison": ("Compare clean-clone replay", "clean-clone-comparison", None),
}
HEX40 = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
MAX_ZIP = 32 * 1024 * 1024
MAX_MEMBER = 8 * 1024 * 1024
MAX_EXPANDED = 64 * 1024 * 1024
MAX_MEMBERS = 200
CATEGORIES = {"unit", "integration", "e2e", "property", "mutation", "edge", "dst", "contract", "metamorphic", "agent", "autonomous"}

class ReviewError(Exception):
    pass

def need(condition, code):
    if not condition:
        raise ReviewError(code)

def sha(value):
    return "sha256:" + hashlib.sha256(value).hexdigest()

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def content_hash(value):
    return sha(canonical(value))

def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate-json-key")
        result[key] = value
    return result

def json_value(raw):
    return json.loads(raw, object_pairs_hook=unique_pairs, parse_constant=lambda _: (_ for _ in ()).throw(ReviewError("nonfinite-json-number")))

def read_regular(path, limit):
    path = Path(path)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    descriptor = os.open(path, flags)
    try:
        info = os.fstat(descriptor)
        need(stat.S_ISREG(info.st_mode) and 0 <= info.st_size <= limit, "unsafe-or-oversized-local-input")
        with os.fdopen(descriptor, "rb", closefd=False) as handle:
            value = handle.read(limit + 1)
        need(len(value) == info.st_size and len(value) <= limit, "changed-or-oversized-local-input")
        return value
    finally:
        os.close(descriptor)

def binding(path, raw):
    return {"path": str(path), "bytes": len(raw), "sha256": sha(raw)}

def safe_relative(value):
    need(isinstance(value, str) and value and "\0" not in value and "\\" not in value, "invalid-member-path")
    path = PurePosixPath(value)
    need(not path.is_absolute() and ".." not in path.parts and "." not in value.split("/"), "unsafe-member-path")
    need(path.as_posix() == value and ":" not in path.parts[0], "noncanonical-member-path")
    return value

def zip_readback(path, expected_digest, expected_size):
    raw = read_regular(path, MAX_ZIP)
    need(type(expected_size) is int and len(raw) == expected_size, "artifact-api-size-mismatch")
    need(isinstance(expected_digest, str) and DIGEST.fullmatch(expected_digest) and sha(raw) == expected_digest, "artifact-api-digest-mismatch")
    files = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        need(len(entries) <= MAX_MEMBERS and sum(e.file_size for e in entries) <= MAX_EXPANDED, "archive-budget-exceeded")
        seen = set()
        for entry in entries:
            name = entry.filename[:-1] if entry.is_dir() else entry.filename
            safe_relative(name)
            need(name.casefold() not in seen, "duplicate-archive-path")
            seen.add(name.casefold())
            need(not entry.flag_bits & 1 and entry.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED), "unsupported-zip-member")
            mode = stat.S_IFMT(entry.external_attr >> 16)
            need(mode in (0, stat.S_IFDIR if entry.is_dir() else stat.S_IFREG), "nonregular-archive-member")
            need(0 <= entry.file_size <= MAX_MEMBER, "member-budget-exceeded")
            body = archive.read(entry)
            need(len(body) == entry.file_size, "member-size-mismatch")
            if not entry.is_dir():
                files[name] = body
    return files, {
        **binding(path, raw), "members_crc_read": len(entries),
        "expanded_bytes": sum(e.file_size for e in entries),
        "files": [{"path": name, "bytes": len(body), "sha256": sha(body)} for name, body in sorted(files.items())],
    }

def json_blocks(log):
    decoder = json.JSONDecoder(object_pairs_hook=unique_pairs)
    blocks = []
    for match in re.finditer(r"(?m)^\{", log):
        try:
            value, _ = decoder.raw_decode(log[match.start():])
        except (ValueError, ReviewError):
            continue
        if isinstance(value, dict):
            blocks.append(value)
    return blocks

def diagnose_log(raw):
    text = ANSI.sub("", raw.decode("utf-8", errors="strict"))
    summaries = re.findall(r"(?m)^(\d+) passed(?:, (\d+) skipped)?(?:, (\d+) subtests passed)? in ([^\n]+)$", text)
    taxonomies = [v for v in json_blocks(text) if isinstance(v.get("categories"), list) and "categories_total" in v]
    taxonomy = None
    if len(taxonomies) == 1:
        source = taxonomies[0]
        taxonomy = {
            "categories_total": source.get("categories_total"),
            "categories_passed": source.get("categories_passed"),
            "passed": source.get("passed"),
            "categories": [{
                "category": row.get("category"), "exit_code": row.get("returncode"),
                "duration_seconds": row.get("duration_seconds"), "passed": row.get("passed"),
                "timed_out": "category timed out after " in str(row.get("output_tail", "")),
            } for row in source["categories"] if isinstance(row, dict)],
        }
    return {
        "sha256": sha(raw),
        "ends_with_harness_ok": text.rstrip().splitlines()[-1:] == ["HARNESS_OK"],
        "primary_or_other_plain_pytest_summaries": [
            {"passed": int(p), "skipped": int(s or 0), "subtests": int(t or 0), "reported_duration": d}
            for p, s, t, d in summaries
        ],
        "taxonomy": taxonomy,
        "explicit_skips": sorted(set(re.findall(r"(?m)^SKIPPED \[[^\n]+$", text))),
        "optional_lane_skip_lines": sorted(set(line for line in text.splitlines() if "lane skipped:" in line or "runtime absent" in line)),
        "retry_performed": False,
    }

def platform_receipt(files, role, commit, tree, source_hashes):
    stem = ROLES[role][1] + ".json"
    need(stem in files, "successful-platform-receipt-missing")
    receipt = json_value(files[stem])
    need(isinstance(receipt, dict), "platform-receipt-not-object")
    expected = {
        "schema_version": "1.1.0", "verification": "local-clean-clone", "evidence_level": "E2",
        "empirical_claim": False, "independent_reproduction": False,
        "commit": commit, "tree": tree, "harness_result": "HARNESS_OK",
        "dependency_install": "uv-sync-locked-dev",
        "pyproject_sha256": source_hashes["pyproject.toml"], "lock_sha256": source_hashes["uv.lock"],
        "harness_log": stem + ".log", "replay_directory": stem + ".replay",
    }
    for key, value in expected.items():
        need(receipt.get(key) == value and (not isinstance(value, bool) or receipt.get(key) is value), "platform-receipt-mismatch:" + key)
    log = files.get(receipt["harness_log"])
    need(isinstance(log, bytes) and receipt.get("harness_log_sha256") == sha(log), "original-harness-log-missing-or-changed")
    diagnosis = diagnose_log(log)
    need(diagnosis["ends_with_harness_ok"], "harness-completion-marker-missing")
    taxonomy = diagnosis["taxonomy"]
    need(taxonomy and taxonomy["passed"] is True and taxonomy["categories_passed"] == taxonomy["categories_total"] == 11, "taxonomy-not-eleven-successful-categories")
    need(len(taxonomy["categories"]) == 11 and {v["category"] for v in taxonomy["categories"]} == CATEGORIES, "taxonomy-category-identity-mismatch")
    need(all(v["passed"] is True and type(v["exit_code"]) is int and v["exit_code"] == 0 and v["timed_out"] is False for v in taxonomy["categories"]), "taxonomy-category-failed")
    need(all(type(v["duration_seconds"]) in (int, float) and math.isfinite(v["duration_seconds"]) and v["duration_seconds"] >= 0 for v in taxonomy["categories"]), "taxonomy-duration-invalid")
    need(bool(diagnosis["primary_or_other_plain_pytest_summaries"]), "primary-test-summary-missing")
    environment = receipt.get("environment")
    need(isinstance(environment, dict) and isinstance(environment.get("packages"), list) and environment["packages"], "runtime-packages-missing")
    need(receipt.get("environment_digest") == content_hash(environment), "environment-digest-mismatch")
    need(isinstance(environment.get("platform"), str) and environment["platform"].startswith(ROLES[role][2]), "platform-role-mismatch")
    need(receipt.get("platform") == environment["platform"] and receipt.get("python") == environment.get("python"), "runtime-top-level-binding-mismatch")
    need(isinstance(environment.get("python"), str) and environment["python"].startswith("3.14."), "unexpected-python-series")
    if role == "macos":
        need(environment.get("native", {}).get("cairo") == "1.18.4", "reviewed-macos-cairo-version-mismatch")
        need(bool(DIGEST.fullmatch(str(environment["native"].get("configured_cairo_binary_sha256", "")))), "configured-cairo-binary-binding-missing")
    need(type(receipt.get("source_date_epoch")) is int, "source-date-epoch-not-integer")
    replay_prefix = receipt["replay_directory"] + "/"
    manifest_body = files.get(replay_prefix + "run-manifest.json")
    need(isinstance(manifest_body, bytes) and sha(manifest_body) == receipt.get("replay_manifest_sha256"), "replay-manifest-missing-or-changed")
    manifest = json_value(manifest_body)
    records = receipt.get("replay_artifacts")
    need(isinstance(records, list) and len(records) == 11, "expected-eleven-replay-artifacts")
    need(manifest.get("artifacts") == records and manifest.get("result_hash") == receipt.get("replay_result_hash"), "replay-manifest-receipt-mismatch")
    seen = set()
    total = 0
    for record in records:
        need(isinstance(record, dict) and set(record) == {"path", "bytes", "sha256", "media_type"}, "invalid-replay-record")
        relative = safe_relative(record["path"])
        need(relative not in seen, "duplicate-replay-record")
        seen.add(relative)
        need(type(record["bytes"]) is int and record["bytes"] >= 0 and isinstance(record["media_type"], str), "invalid-replay-record-types")
        body = files.get(replay_prefix + relative)
        need(isinstance(body, bytes) and len(body) == record["bytes"] and sha(body) == record["sha256"], "retained-replay-artifact-missing-or-changed")
        total += len(body)
    configuration = dict(manifest["configuration"])
    need(configuration.pop("source_date_epoch") == str(receipt["source_date_epoch"]), "replay-epoch-mismatch")
    result_payload = {"tasks": manifest["task_ids"], "trials": manifest["trial_ids"], "evaluations": manifest["evaluation_ids"], "artifacts": records, "configuration": configuration, "costs": manifest["costs"]}
    need(content_hash(result_payload) == receipt["replay_result_hash"], "recomputed-replay-result-hash-mismatch")
    expected_files = {stem, stem + ".log", replay_prefix + "run-manifest.json", replay_prefix + "prov.jsonld", replay_prefix + "ro-crate-metadata.json"} | {replay_prefix + r["path"] for r in records}
    need(set(files) == expected_files, "unexpected-or-missing-retained-platform-file")
    return {
        "receipt": receipt, "receipt_filename": stem, "receipt_sha256": sha(files[stem]),
        "harness": diagnosis, "environment": environment, "environment_digest": receipt["environment_digest"],
        "replay_manifest_sha256": receipt["replay_manifest_sha256"], "replay_result_hash": receipt["replay_result_hash"],
        "replay_artifacts_verified": 11, "replay_artifact_bytes_verified": total,
        "fixture_manifest_benchmark_commit": manifest.get("benchmark_commit"),
        "actual_source_identity_authority": "Outer clean-clone receipt commit/tree and provider checkout observation",
    }

def comparison_receipt(files, platforms, commit, tree):
    need(set(files) == {"clean-clone-comparison.json"}, "unexpected-comparison-artifact-layout")
    raw = files["clean-clone-comparison.json"]
    report = json_value(raw)
    expected = {"schema_version": "1.0.0", "verification": "cross-environment-clean-clone", "commit": commit, "tree": tree, "evidence_level": "E2", "empirical_claim": False, "independent_reproduction": False, "passed": True, "replay_artifacts_verified": True}
    for key, value in expected.items():
        need(report.get(key) == value and (not isinstance(value, bool) or report.get(key) is value), "comparison-field-mismatch:" + key)
    a, b = platforms["ubuntu"]["receipt"], platforms["macos"]["receipt"]
    need(a["environment"]["platform"] != b["environment"]["platform"], "comparison-platforms-not-distinct")
    for key in ("source_date_epoch", "replay_result_hash", "replay_artifacts"):
        need(a[key] == b[key], "cross-platform-replay-differs:" + key)
    need(report.get("replay_result_hash") == a["replay_result_hash"], "comparison-result-hash-mismatch")
    received = report.get("receipts")
    need(isinstance(received, list) and len(received) == 2, "comparison-needs-two-receipt-bindings")
    by_file = {row["file"]: row for row in received}
    need(len(by_file) == 2 and set(by_file) == {v["receipt_filename"] for v in platforms.values()}, "comparison-receipt-identities-mismatch")
    for value in platforms.values():
        row = by_file[value["receipt_filename"]]
        expected_row = {"file": value["receipt_filename"], "sha256": value["receipt_sha256"], "replay_manifest_sha256": value["replay_manifest_sha256"], "environment_digest": value["environment_digest"], "environment": value["environment"]}
        need(row == expected_row, "comparison-original-receipt-binding-mismatch")
    return {"report_sha256": sha(raw), "actual_hosted_comparison_verified": True, "replay_result_hash": a["replay_result_hash"], "artifact_pairs_equal": 11, "receipt_bindings_verified": 2}

def git_bytes(repo, commit, path):
    size = subprocess.run(["git", "-C", str(repo), "cat-file", "-s", commit + ":" + path], check=True, capture_output=True, text=True, timeout=15)
    need(int(size.stdout) <= MAX_MEMBER, "source-input-budget-exceeded")
    return subprocess.run(["git", "-C", str(repo), "show", commit + ":" + path], check=True, capture_output=True, timeout=15).stdout

def literal_assignment(tree, name):
    nodes = [n.value for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    nodes.extend(n.value for n in tree.body if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.target.id == name)
    need(len(nodes) == 1, "source-config-assignment-missing")
    return ast.literal_eval(nodes[0])

def observed_checkout(log, expected):
    text = log.decode("utf-8")
    lines = text.splitlines()
    commits = []
    for i, line in enumerate(lines[:-1]):
        if "git log -1 --format=%H" in line:
            value = lines[i + 1].split()[-1]
            if HEX40.fullmatch(value):
                commits.append(value)
    need(expected in commits, "provider-job-checkout-log-mismatch")
    return commits

def review(repo, observation_path):
    raw = read_regular(observation_path, 8 * 1024 * 1024)
    context = json_value(raw)
    need(context.get("schema_version") == "pelicanbench.clean-clone-provider-inputs.v1", "observation-schema-mismatch")
    expected = context["expected"]
    head, run_id, attempt = expected["head_sha"], expected["run_id"], expected["run_attempt"]
    need(isinstance(head, str) and HEX40.fullmatch(head), "expected-head-missing")
    need(type(run_id) is int and run_id > 0 and type(attempt) is int and attempt > 0, "expected-run-identity-missing")
    run, head_object, executed = context["run"], context["head_commit"], context["executed_commit"]
    need(run["id"] == run_id and run["run_attempt"] == attempt and run["head_sha"] == head, "provider-run-identity-mismatch")
    need(run["repository"]["full_name"] == REPOSITORY and run["path"] == WORKFLOW and run["event"] == "pull_request", "provider-workflow-scope-mismatch")
    need(any(p["number"] == expected["pull_request"] for p in run["pull_requests"]), "provider-pull-request-binding-missing")
    need(head_object["sha"] == head and executed["sha"] == expected["executed_checkout_sha"], "provider-commit-object-mismatch")
    merge = executed["sha"]
    need(HEX40.fullmatch(merge) is not None, "executed-commit-invalid")
    tree = head_object["commit"]["tree"]["sha"]
    need(tree == executed["commit"]["tree"]["sha"] == expected["tree_sha"], "executed-tree-not-requested-head-tree")
    need(merge == head or head in {p["sha"] for p in executed["parents"]}, "executed-merge-does-not-contain-head")
    local_tree = subprocess.run(["git", "-C", str(repo), "rev-parse", head + "^{tree}"], check=True, capture_output=True, text=True, timeout=15).stdout.strip()
    need(local_tree == tree, "local-immutable-head-tree-mismatch")
    sources = {p: git_bytes(repo, head, p) for p in SOURCE_PATHS}
    source_hashes = {p: sha(b) for p, b in sources.items()}
    for p, value in CONTRACTS.items():
        need(source_hashes[p] == value, "reviewed-contract-changed:" + p)
    matrix = ast.parse(sources["scripts/run_test_matrix.py"])
    overrides = literal_assignment(matrix, "CATEGORY_TIMEOUT_SECONDS")
    default = literal_assignment(matrix, "DEFAULT_CATEGORY_TIMEOUT_SECONDS")
    selectors = literal_assignment(matrix, "CATEGORY_SELECTORS")
    need(set(selectors) == CATEGORIES, "source-taxonomy-selector-set-changed")
    expected_limits = expected["category_timeouts"]
    actual_limits = {name: overrides.get(name, default) for name in CATEGORIES}
    need(actual_limits == expected_limits and all(type(v) is int and v > 0 for v in actual_limits.values()), "source-watchdog-expectation-mismatch")
    jobs = {j["id"]: j for j in context["jobs"]}
    artifacts = {a["id"]: a for a in context["artifacts"]}
    result = {"schema_version": "pelicanbench.clean-clone-receiving-readback.v1", "repository": REPOSITORY, "observation": binding(observation_path, raw), "head_sha": head, "tree_sha": tree, "executed_checkout_sha": merge, "execution_merge_tree_equals_head_tree": True, "run_id": run_id, "run_attempt": attempt, "pull_request": expected["pull_request"], "workflow": WORKFLOW, "source_hashes": source_hashes, "category_timeouts": actual_limits, "run_status": run["status"], "run_conclusion": run["conclusion"], "jobs": {}, "passed": False, "new_workflow_or_harness_run": False, "rerun_performed": False, "evidence_level": "E2", "independent_reproduction": False, "empirical_claim": False, "production_acceptance": False}
    platform_values = {}
    comparison_files = None
    for role, (job_name, artifact_name, _) in ROLES.items():
        supplied = context["inputs"][role]
        job = jobs[supplied["job_id"]]
        need(job["name"] == job_name and job["run_id"] == run_id and job["run_attempt"] == attempt and job["head_sha"] == head, "provider-job-identity-mismatch")
        item = {"job_id": job["id"], "name": job["name"], "status": job["status"], "conclusion": job["conclusion"], "accepted": False, "errors": []}
        result["jobs"][role] = item
        try:
            job_log = None
            if supplied.get("job_log_path"):
                job_log = read_regular(supplied["job_log_path"], 16 * 1024 * 1024)
                item["provider_job_log"] = binding(supplied["job_log_path"], job_log)
                item["observed_checkouts"] = observed_checkout(job_log, merge)
            if job["conclusion"] == "success":
                need(job_log is not None, "successful-job-original-log-required")
            if supplied.get("artifact_id") is None:
                need(job["conclusion"] != "success", "successful-job-artifact-missing")
                item["errors"].append("no-retained-artifact-for-unsuccessful-job")
                continue
            artifact = artifacts[supplied["artifact_id"]]
            need(artifact["name"] == artifact_name and artifact["workflow_run"]["id"] == run_id and artifact["workflow_run"]["head_sha"] == head, "provider-artifact-identity-mismatch")
            files, archive = zip_readback(supplied["zip_path"], artifact["digest"], artifact["size_in_bytes"])
            item["artifact"] = {"id": artifact["id"], "name": artifact["name"], **archive}
            if job_log is not None:
                need(re.search(r"Artifact ID(?:\s+|: )" + str(artifact["id"]) + r"\b", job_log.decode("utf-8")) is not None, "artifact-upload-job-binding-missing")
            if role == "comparison":
                comparison_files = files
            else:
                log_key = artifact_name + ".json.log"
                if log_key in files:
                    item["harness_diagnosis"] = diagnose_log(files[log_key])
                value = platform_receipt(files, role, merge, tree, source_hashes)
                platform_values[role] = value
                item["validation"] = {k: v for k, v in value.items() if k != "receipt"}
                item["artifact_validation_passed"] = True
                item["accepted"] = job["status"] == "completed" and job["conclusion"] == "success"
        except ReviewError as error:
            item["errors"].append(str(error))
        except (KeyError, TypeError, ValueError, OSError, zipfile.BadZipFile) as error:
            item["errors"].append("invalid-artifact-or-observation:" + type(error).__name__)
    comparison = result["jobs"]["comparison"]
    if comparison_files is not None:
        try:
            need(set(platform_values) == {"ubuntu", "macos"}, "comparison-needs-two-validated-original-platform-artifacts")
            comparison["validation"] = comparison_receipt(comparison_files, platform_values, merge, tree)
            comparison["accepted"] = comparison["status"] == "completed" and comparison["conclusion"] == "success" and not comparison["errors"]
        except ReviewError as error:
            comparison["errors"].append(str(error))
        except (KeyError, TypeError, ValueError) as error:
            comparison["errors"].append("invalid-comparison:" + type(error).__name__)
    result["passed"] = run["status"] == "completed" and run["conclusion"] == "success" and all(j["accepted"] and not j["errors"] for j in result["jobs"].values())
    result["limitations"] = [
        "Provider JSON and logs must be collected independently from the stated GitHub API/run; this offline helper does not authenticate those input files itself.",
        "Success requires both actual platform jobs and the separately executed comparison job, not a newly generated local comparison report.",
        "Conditional skips and observed native runtime versions remain explicit. No independent study, scientific, production or immutable-image acceptance is implied.",
        "A failed or incomplete execution remains failed/incomplete; this helper never retries jobs or changes source.",
    ]
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--observations", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    need(not args.output.exists(), "output-exists-do-not-overwrite-evidence")
    try:
        result = review(args.repo, args.observations)
    except ReviewError as error:
        result = {"schema_version": "pelicanbench.clean-clone-receiving-readback.v1", "passed": False, "stage": "source-or-provider-binding", "error": str(error), "rerun_performed": False}
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError) as error:
        result = {"schema_version": "pelicanbench.clean-clone-receiving-readback.v1", "passed": False, "stage": "input-readback", "error_type": type(error).__name__, "rerun_performed": False}
    result["helper_sha256"] = sha(read_regular(__file__, MAX_MEMBER))
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    raw = read_regular(args.output, MAX_MEMBER)
    print(json.dumps({"output": str(args.output), "sha256": sha(raw), "passed": result["passed"]}))
    return 0 if result["passed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())

