"""Offline, source-bound handoffs for the existing nine-cell SVG canary.

This module never constructs an adapter, calls a provider, or admits a campaign.
``ready`` means the supplied technical inputs and scoped authorization are consistent.
It does not authenticate a reviewer, re-check provider terms/prices online, or enforce
a monetary cap in the existing executor.

Configuration is JSON with optional ``benchmark_commit``, ``environment_digest``,
``environment_evidence`` and ``models``. Model keys must be registered plan IDs; each
entry may supply ``base_url``, ``model_revision``, ``api_key_environment`` (a name,
never a value), ``local_zero_cost`` and terms/price/authorization evidence references.
References are repository-relative JSON files described by ``path``, ``sha256`` and
``bytes``. The report exposes the authorization ``scope_hash`` before approval exists,
so an operator can review a concrete handoff without a circular commitment.
"""

from __future__ import annotations

import hashlib
import importlib
import importlib.metadata
import ipaddress
import json
import math
import os
import platform
import re
import stat
import subprocess  # nosec B404
import sys
from collections.abc import Mapping
from datetime import UTC, date, datetime
from pathlib import Path, PurePosixPath
from typing import Any, TypeGuard, cast
from urllib.parse import urlsplit

from .campaign import CampaignPolicy, PriceSchedule
from .candidate import candidate_commitment_payload
from .io import content_hash, file_hash, read_json
from .models import ArtifactRecord
from .pilot import load_tasks
from .protocol import verify_study_protocol
from .qualification import load_default_model_qualification_plan
from .registry import RuntimePromptProfile, load_runtime_profiles, runtime_profile_for_model

_MAX_JSON_BYTES = 1_048_576
_MAX_MODELS = 100
_MAX_OUTPUT_TOKENS = 1_000_000
_CONFIG_FIELDS = frozenset(
    {"benchmark_commit", "environment_digest", "environment_evidence", "models"}
)
_MODEL_FIELDS = frozenset(
    {
        "base_url",
        "model_revision",
        "api_key_environment",
        "local_zero_cost",
        "terms_evidence",
        "price_evidence",
        "authorization_evidence",
    }
)
_INPUT_FILES = (
    "benchmark/models/prospective-panel.json",
    "benchmark/tasks/v1-candidate-canary.jsonl",
    "benchmark/tasks/v1-candidate-design.json",
    "benchmark/tasks/v1-candidate-commitment.json",
    "benchmark/tasks/v1-candidate.jsonl",
    "benchmark/protocol/v1-study-lock.json",
    "benchmark/protocol/lock-spec.json",
    "pyproject.toml",
    "uv.lock",
)


def observe_qualification_environment(root: str | Path) -> dict[str, Any]:
    """Describe the actual local runtime without environment-variable values or paths.

    The digest identifies this observed package/native runtime; it is not an immutable
    operating-system image or an observation of a remote model-serving environment.
    """
    project = Path(root)
    packages = sorted(
        (
            {"name": str(item.metadata["Name"]), "version": item.version}
            for item in importlib.metadata.distributions()
        ),
        key=lambda item: (item["name"].casefold(), item["version"]),
    )
    return {
        "schema_version": "1.0.0",
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "native": {
            "cairo": cast("str", importlib.import_module("cairocffi").cairo_version_string())
        },
        "packages": packages,
        "lock_sha256": file_hash(project / "uv.lock"),
        "pyproject_sha256": file_hash(project / "pyproject.toml"),
    }


def _git(project: Path, *arguments: str) -> str | None:
    try:
        result = subprocess.run(  # nosec B603 B607
            ["git", "-c", "core.fsmonitor=false", *arguments],
            cwd=project,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def _date(value: object) -> date | None:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 2_048


def _finite_nonnegative(value: object) -> TypeGuard[int | float]:
    # Do not coerce an arbitrary JSON integer to float before checking its range.
    if type(value) is int:
        return 0 <= value <= sys.float_info.max
    return type(value) is float and math.isfinite(value) and value >= 0


def _safe_file(project: Path, relative: object, *, maximum_bytes: int) -> Path:
    if not isinstance(relative, str) or not relative or "\\" in relative or "\x00" in relative:
        raise ValueError("invalid evidence path")
    path = PurePosixPath(relative)
    if path.is_absolute() or ".." in path.parts or path.as_posix() != relative:
        raise ValueError("invalid evidence path")
    target = project / relative
    if not target.resolve().is_relative_to(project):
        raise ValueError("evidence path escapes its root")
    for parent in (target, *target.parents):
        if parent == project:
            break
        if parent.is_symlink():
            raise ValueError("evidence paths cannot contain symlinks")
    info = target.stat()
    if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= maximum_bytes:
        raise ValueError("evidence must be a bounded nonempty regular file")
    return target


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON fields")
        result[key] = value
    return result


def _reject_constant(_value: str) -> None:
    raise ValueError("nonfinite JSON values")


def _evidence(
    project: Path, reference: object, name: str, blockers: list[str]
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    if reference is None:
        blockers.append(f"{name}-evidence-missing")
        return None, None
    try:
        if not isinstance(reference, Mapping):
            raise ValueError("invalid evidence reference")
        fields = cast("Mapping[str, Any]", reference)
        if set(fields) != {"path", "sha256", "bytes"}:
            raise ValueError("invalid evidence reference")
        record = ArtifactRecord.model_validate(
            {**fields, "media_type": "application/json"}, strict=True
        )
        path = _safe_file(project, record.path, maximum_bytes=_MAX_JSON_BYTES)
        if path.stat().st_size != record.bytes or file_hash(path) != record.sha256:
            raise ValueError("evidence bytes differ from the supplied reference")
        value: object = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
        if not isinstance(value, dict):
            raise ValueError("evidence must be an object")
    except (OSError, ValueError, TypeError, RecursionError, RuntimeError):
        # Do not copy arbitrary JSON, filenames or exception text into public reports.
        blockers.append(f"{name}-evidence-invalid")
        return None, None
    return cast("dict[str, Any]", value), record.model_dump(exclude={"media_type"})


def _source(project: Path) -> tuple[dict[str, Any], list[str]]:
    blockers: list[str] = []
    commit = _git(project, "rev-parse", "--verify", "HEAD")
    tree = _git(project, "rev-parse", "HEAD^{tree}")
    top = _git(project, "rev-parse", "--show-toplevel")
    status = _git(project, "status", "--porcelain=v1", "--untracked-files=all")
    if commit is None or tree is None or top is None or Path(top).resolve() != project:
        blockers.append("checkout-unavailable")
    if status is None:
        blockers.append("checkout-content-unverified")
    elif status:
        blockers.append("checkout-has-uncommitted-changes")
    records: list[dict[str, Any]] = []
    for relative in _INPUT_FILES:
        try:
            path = _safe_file(project, relative, maximum_bytes=8 * _MAX_JSON_BYTES)
            payload = path.read_bytes()
            header = b"blob " + str(len(payload)).encode("ascii") + b"\x00"
            git_digest = hashlib.sha1(header + payload, usedforsecurity=False).hexdigest()
            matches_commit = _git(project, "rev-parse", f"HEAD:{relative}") == git_digest
            if not matches_commit:
                blockers.append(f"source-input-does-not-match-commit:{relative}")
            records.append(
                {
                    "path": relative,
                    "sha256": content_hash(payload),
                    "bytes": len(payload),
                    "matches_commit": matches_commit,
                }
            )
        except (OSError, ValueError):
            blockers.append(f"source-input-unavailable:{relative}")
    return {
        "commit": commit,
        "tree": tree,
        "clean": status == "" if status is not None else None,
        "files": records,
        "content_hash": content_hash(records),
    }, blockers


def _protocol(project: Path, blockers: list[str]) -> dict[str, Any]:
    try:
        path = project / "benchmark/protocol/v1-study-lock.json"
        result = verify_study_protocol(project, path)
        lock = read_json(path)
        payload = result.as_dict() | {
            "protocol_revision": lock["protocol_revision"],
            "lock_hash": file_hash(path),
        }
        if not result.valid:
            blockers.append("protocol-verification-failed")
        if candidate_commitment_payload(project) != read_json(
            project / "benchmark/tasks/v1-candidate-commitment.json"
        ):
            blockers.append("candidate-commitment-mismatch")
        tasks = {
            task.task_id: task
            for task in load_tasks(project / "benchmark/tasks/v1-candidate.jsonl")
        }
        canaries = load_tasks(project / "benchmark/tasks/v1-candidate-canary.jsonl")
        if (
            len(canaries) != 9
            or len({task.task_id for task in canaries}) != 9
            or any(tasks.get(task.task_id) != task for task in canaries)
        ):
            blockers.append("canary-task-content-mismatch")
        return payload
    except (OSError, ValueError, KeyError, TypeError):
        blockers.append("protocol-input-invalid")
        return {"valid": False, "lock_hash": None, "protocol_revision": None}


def _environment(project: Path, config: Mapping[str, Any], blockers: list[str]) -> dict[str, Any]:
    observed = observe_qualification_environment(project)
    digest = content_hash(observed)
    supplied, record = _evidence(
        project, config.get("environment_evidence"), "environment", blockers
    )
    expected = config.get("environment_digest")
    if expected is None:
        blockers.append("environment-digest-missing")
    elif not isinstance(expected, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", expected):
        blockers.append("environment-digest-invalid")
    elif supplied is None:
        blockers.append("environment-self-attested")
    elif content_hash(supplied) != expected or expected != digest or supplied != observed:
        blockers.append("environment-evidence-does-not-match-runtime")
    return {"observed": observed, "observed_digest": digest, "evidence": record}


def _base_url(value: object) -> str | None:
    if not _text(value) or not isinstance(value, str):
        return None
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
            or any(char.isspace() for char in value)
        ):
            return None
        _ = parsed.port
    except ValueError:
        return None
    return value.rstrip("/")


def _loopback(url: str | None) -> bool:
    if url is None:
        return False
    hostname = urlsplit(url).hostname
    if hostname == "localhost":
        return True
    try:
        return ipaddress.ip_address(hostname or "").is_loopback
    except ValueError:
        return False


def _identity_matches(value: Mapping[str, Any], identity: Mapping[str, Any]) -> bool:
    return all(value.get(key) == expected for key, expected in identity.items())


def _terms(
    project: Path,
    config: Mapping[str, Any],
    identity: Mapping[str, Any],
    day: str,
    blockers: list[str],
) -> dict[str, Any] | None:
    value, record = _evidence(project, config.get("terms_evidence"), "terms", blockers)
    if value is not None and (
        not _identity_matches(value, identity)
        or value.get("redistribution_permitted") is not True
        or value.get("reviewed_on") != day
        or not _text(value.get("reviewer"))
        or not _text(value.get("source"))
    ):
        blockers.append("terms-review-scope-or-date-invalid")
    return record


def _price(
    project: Path,
    config: Mapping[str, Any],
    identity: Mapping[str, Any],
    day: date,
    local: bool,
    blockers: list[str],
) -> tuple[PriceSchedule | None, dict[str, Any] | None]:
    if local and config.get("price_evidence") is None:
        return None, None
    value, record = _evidence(project, config.get("price_evidence"), "price", blockers)
    if value is None:
        return None, record
    if (
        not _identity_matches(value, identity)
        or not all(
            _finite_nonnegative(value.get(key))
            for key in ("input_per_million", "output_per_million", "request_fee")
        )
        or not _text(value.get("currency"))
        or not _text(value.get("source"))
    ):
        blockers.append("price-scope-or-values-invalid")
        return None, record
    effective = _date(value.get("effective_at"))
    expiry = _date(value.get("valid_through"))
    if effective is None or expiry is None or not effective <= day <= expiry:
        blockers.append("price-not-current-for-checked-date")
        return None, record
    if local and any(
        value[key] != 0 for key in ("input_per_million", "output_per_million", "request_fee")
    ):
        blockers.append("local-zero-cost-conflicts-with-price")
    return PriceSchedule(
        model_id=str(identity["model_id"]),
        currency=str(value["currency"]),
        input_per_million=float(value["input_per_million"]),
        output_per_million=float(value["output_per_million"]),
        request_fee=float(value["request_fee"]),
        effective_at=str(value["effective_at"]),
        source=str(value["source"]),
    ), record


def _authorization(
    project: Path,
    config: Mapping[str, Any],
    *,
    scope_hash: str | None,
    requests: int,
    output_tokens: int | None,
    day: str,
    local: bool,
    price: PriceSchedule | None,
    blockers: list[str],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    value, record = _evidence(
        project, config.get("authorization_evidence"), "authorization", blockers
    )
    cost: dict[str, Any] = {
        "mode": "local-zero-cost-attestation" if local else "supplied-provider-price",
        "estimated_cost": None,
        "estimated_cost_with_reserve": None,
        "authorized_cost": None,
        "currency": None,
        "spend_cap_enforced": False,
    }
    if value is None:
        return cost, record
    if (
        value.get("purpose") != "svg-canary"
        or value.get("approved") is not True
        or not _text(value.get("reviewer"))
        or value.get("valid_on") != day
        or scope_hash is None
        or value.get("scope_hash") != scope_hash
        or type(value.get("maximum_requests")) is not int
        or value["maximum_requests"] != requests
        or type(value.get("maximum_generated_tokens")) is not int
        or value["maximum_generated_tokens"] != output_tokens
        or value.get("local_zero_cost") is not local
    ):
        blockers.append("authorization-scope-or-date-invalid")
    maximum = value.get("maximum_cost")
    input_tokens = value.get("input_tokens_per_request")
    currency = value.get("currency")
    if (
        not _finite_nonnegative(maximum)
        or not _text(currency)
        or type(input_tokens) is not int
        or not 1 <= input_tokens <= _MAX_OUTPUT_TOKENS
    ):
        blockers.append("authorization-budget-invalid")
        return cost, record
    cost.update(authorized_cost=maximum, currency=currency, input_tokens_per_request=input_tokens)
    if local:
        if maximum != 0:
            blockers.append("local-zero-cost-authorization-must-be-zero")
        cost.update(estimated_cost=0.0, estimated_cost_with_reserve=0.0)
    elif price is not None and output_tokens is not None and requests > 0:
        if currency != price.currency:
            blockers.append("authorization-price-currency-mismatch")
        estimate = requests * price.estimate(
            input_tokens=input_tokens, output_tokens=output_tokens // requests
        )
        reserved = estimate * (1 + CampaignPolicy().reserve_fraction)
        if not math.isfinite(estimate) or not math.isfinite(reserved):
            blockers.append("price-estimate-not-finite")
            return cost, record
        cost.update(estimated_cost=estimate, estimated_cost_with_reserve=reserved)
        if reserved > maximum:
            blockers.append("authorization-budget-below-estimate")
    return cost, record


def _profile_summary(profile: RuntimePromptProfile | None) -> dict[str, Any] | None:
    if profile is None:
        return None
    return {
        "profile_id": profile.profile_id,
        "sha256": content_hash(profile.model_dump(mode="json")),
        "endpoint_kind": profile.endpoint_kind,
        "status": profile.status,
        "max_tokens": profile.max_tokens,
        "temperature": profile.temperature,
        "timeout_seconds": profile.timeout_seconds or 180,
    }


def _configuration(
    value: object,
) -> tuple[dict[str, Any], dict[str, Mapping[str, Any]]]:
    if value is None:
        return {}, {}
    if not isinstance(value, Mapping):
        raise ValueError("canary configuration must be a JSON object")
    config = dict(cast("Mapping[str, Any]", value))
    model_values: object = config.get("models", {})
    if not set(config).issubset(_CONFIG_FIELDS) or not isinstance(model_values, Mapping):
        raise ValueError("invalid canary configuration fields")
    models = cast("Mapping[object, object]", model_values)
    if len(models) > _MAX_MODELS:
        raise ValueError("too many model configurations")
    selected: dict[str, Mapping[str, Any]] = {}
    for key, fields in models.items():
        if not isinstance(key, str) or not isinstance(fields, Mapping):
            raise ValueError("invalid model configuration")
        inputs = cast("Mapping[str, Any]", fields)
        if not set(inputs).issubset(_MODEL_FIELDS):
            raise ValueError(
                "invalid canary configuration fields; credentials must be environment names"
            )
        selected[key] = inputs
    return config, selected


def build_qualification_readiness(
    root: str | Path,
    *,
    configuration: Mapping[str, Any] | None = None,
    runtime_profiles: str | Path = "hf/runtime-profiles.json",
    model_id: str | None = None,
    checked_on: str | None = None,
) -> dict[str, Any]:
    """Report missing/verified inputs for registered canaries, without executing them.

    ``checked_on`` is an explicit UTC date, defaulting to today's UTC date. A clean
    committed checkout, matching current protocol/task bytes and a freshly observed
    runtime are checked independently of the supplied configuration. A named credential
    produces only a presence Boolean. No credential variable is inspected otherwise.
    """
    project = Path(root).resolve()
    day_string = checked_on if checked_on is not None else datetime.now(UTC).date().isoformat()
    day = _date(day_string)
    if day is None:
        raise ValueError("checked_on must be a UTC date in YYYY-MM-DD form")
    config, selected_configs = _configuration(configuration)
    plan = load_default_model_qualification_plan(project)
    registered = sorted(str(value) for value in plan["models"])
    if not registered or len(registered) > _MAX_MODELS:
        raise ValueError("qualification plan must contain a bounded nonempty model set")
    if set(selected_configs) - set(registered) or (
        model_id is not None and model_id not in registered
    ):
        raise ValueError("configuration references a model outside the registered canary plan")
    source, common = _source(project)
    expected_commit = config.get("benchmark_commit")
    if expected_commit is None:
        common.append("benchmark-commit-missing")
    elif not isinstance(expected_commit, str) or not re.fullmatch(r"[0-9a-f]{40}", expected_commit):
        common.append("benchmark-commit-invalid")
    elif expected_commit != source["commit"]:
        common.append("benchmark-commit-mismatch")
    protocol = _protocol(project, common)
    environment = _environment(project, config, common)
    profile_registry = None
    profile_source = None
    try:
        supplied_path = Path(runtime_profiles)
        relative = (
            supplied_path.relative_to(project).as_posix()
            if supplied_path.is_absolute()
            else supplied_path.as_posix()
        )
        profile_path = _safe_file(project, relative, maximum_bytes=_MAX_JSON_BYTES)
        profile_registry = load_runtime_profiles(profile_path)
        if len(profile_registry.profiles) > _MAX_MODELS:
            raise ValueError("too many runtime profiles")
        profile_source = {
            "path": relative,
            "sha256": file_hash(profile_path),
            "bytes": profile_path.stat().st_size,
        }
    except (OSError, ValueError, TypeError):
        common.append("runtime-profiles-invalid")
    plan_hash = content_hash(plan)
    reports: list[dict[str, Any]] = []
    for selected in registered if model_id is None else [model_id]:
        blockers = list(common)
        inputs = selected_configs.get(selected, {})
        cells = [cell for cell in plan["cells"] if cell["model_id"] == selected]
        requests = len(cells)
        if requests != 9 or len({cell["cell_id"] for cell in cells}) != 9:
            blockers.append("canary-plan-does-not-have-nine-unique-cells")
        profile = None
        if profile_registry is not None:
            try:
                profile = runtime_profile_for_model(profile_registry, selected)
            except ValueError:
                blockers.append("runtime-profile-ambiguous")
        if profile is None:
            blockers.append("runtime-profile-missing")
        elif (
            profile.status not in {"active", "experimental"}
            or profile.endpoint_kind != "openai-compatible"
            or profile.max_tokens > _MAX_OUTPUT_TOKENS
            or not math.isfinite(profile.temperature)
        ):
            blockers.append("runtime-profile-not-executable-for-this-canary")
        profile_info = _profile_summary(profile)
        maximum_output = requests * profile.max_tokens if profile is not None else None
        base_url = _base_url(inputs.get("base_url"))
        if base_url is None:
            blockers.append(
                "endpoint-missing" if inputs.get("base_url") is None else "endpoint-invalid"
            )
        revision = inputs.get("model_revision")
        if revision is None:
            blockers.append("model-revision-missing")
        elif (
            not _text(revision)
            or str(revision).casefold().rsplit("/", 1)[-1]
            in {
                "main",
                "master",
                "latest",
                "unknown",
                "local",
                "unresolved",
                "placeholder",
            }
            or str(revision).casefold().startswith("unresolved")
        ):
            blockers.append("model-revision-not-pinned")
            revision = None
        key_name = inputs.get("api_key_environment")
        present = None
        if key_name is not None:
            if not isinstance(key_name, str) or not re.fullmatch(
                r"[A-Za-z_][A-Za-z0-9_]{0,127}", key_name
            ):
                blockers.append("credential-environment-name-invalid")
                key_name = None
            else:
                present = bool(os.environ.get(key_name))
                if not present:
                    blockers.append("credential-unavailable")
        local = inputs.get("local_zero_cost", False)
        if type(local) is not bool:
            blockers.append("local-zero-cost-flag-invalid")
            local = False
        if local and not _loopback(base_url):
            blockers.append("local-zero-cost-requires-loopback-endpoint")
        identity = {"model_id": selected, "model_revision": revision, "base_url": base_url}
        terms_record = _terms(project, inputs, identity, day_string, blockers)
        price, price_record = _price(project, inputs, identity, day, local, blockers)
        settings = None
        if profile is not None and base_url is not None and revision is not None:
            # This is the existing CLI adapter configuration, not a second executor.
            settings = {
                **identity,
                "adapter_id": f"openai-compatible:{profile.profile_id}",
                "api_key_environment": key_name,
                "system_prompt": profile.system_prompt,
                "first_user_prefix": profile.first_user_prefix,
                "assistant_prefill": profile.assistant_prefill,
                "temperature": profile.temperature,
                "max_tokens": profile.max_tokens,
                "timeout_seconds": profile.timeout_seconds or 180,
            }
        scope = {
            **identity,
            "checked_on": day_string,
            "benchmark_commit": source["commit"],
            "source_content_hash": source["content_hash"],
            "source_tree": source["tree"],
            "protocol_lock_hash": protocol["lock_hash"],
            "plan_hash": plan_hash,
            "profile": profile_info,
            "runtime_profiles_source": profile_source,
            "environment_digest": environment["observed_digest"],
            "adapter_configuration_hash": content_hash(settings) if settings is not None else None,
            "maximum_requests": requests,
            "maximum_generated_tokens": maximum_output,
            "local_zero_cost": local,
            "terms_evidence": terms_record,
            "price_evidence": price_record,
        }
        scope_hash = content_hash(scope) if settings is not None else None
        cost, authorization_record = _authorization(
            project,
            inputs,
            scope_hash=scope_hash,
            requests=requests,
            output_tokens=maximum_output,
            day=day_string,
            local=local,
            price=price,
            blockers=blockers,
        )
        reports.append(
            {
                **identity,
                "ready": not blockers,
                "blockers": sorted(set(blockers)),
                "registered_cells": requests,
                "cells": cells,
                "maximum_requests": requests,
                "maximum_attempts_per_cell": 1,
                "maximum_generated_tokens": maximum_output,
                "profile": profile_info,
                "runtime_profiles_source": profile_source,
                "credential_environment": key_name,
                "credential_present": present,
                "credential_checked": present is not None,
                "adapter_configuration_hash": scope["adapter_configuration_hash"],
                "scope": scope,
                "scope_hash": scope_hash,
                "cost": cost,
                "evidence": {
                    "terms": terms_record,
                    "price": price_record,
                    "authorization": authorization_record,
                },
                "production_eligible": False,
            }
        )
    report = {
        "schema_version": "1.0.0",
        "checked_on": day_string,
        "status": "ready-for-reviewed-canary"
        if all(item["ready"] for item in reports)
        else "blocked",
        "ready": all(item["ready"] for item in reports),
        "blockers": sorted(set(common)),
        "source": source,
        "protocol": protocol,
        "environment": environment,
        "plan_hash": plan_hash,
        "benchmark_release": plan["benchmark_release"],
        "models": reports,
        "evidence_level": "E2",
        "production_eligible": False,
        "empirical_release_claim_permitted": False,
        "campaign_admission_permitted": False,
        "executed_cells": 0,
        "limitations": [
            "Offline consistency checks do not verify provider reachability or a served model revision.",
            "Terms, prices and reviewer authority are supplied evidence, not independently authenticated online.",
            "Cost uses the supplied input-token assumption and current profile output bound with the campaign reserve; the executor does not enforce a monetary cap.",
            "The environment snapshot observes the local qualification process, not an immutable OS image or remote serving runtime.",
            "Readiness does not execute a canary, qualify semantics, admit a campaign or grant publication authority.",
        ],
    }
    return report | {"report_hash": content_hash(report)}


__all__ = ["build_qualification_readiness", "observe_qualification_environment"]
