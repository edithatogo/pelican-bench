"""Synthetic SVG corpus replay, retained failures and bounded delta reduction.

Target calls run in this process. Callers must impose an outer process deadline;
the evaluation limit below bounds reduction attempts, not a hanging target call.
"""

from __future__ import annotations

import hashlib
import json
import platform
import random
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Annotated, Literal

import cairocffi
from pydantic import BaseModel, ConfigDict, Field

from .fuzzing import DEFAULT_MUTATIONS, Mutation
from .io import atomic_write_text, write_json
from .render import SVGRenderError, render_svg
from .svg import inspect_svg

MAX_INPUT_BYTES = 65_536
MAX_MANIFEST_BYTES = 65_536
MAX_CORPUS_CASES = 32
SOURCE_FILES = (
    "src/pelicanbench/__init__.py",
    "src/pelicanbench/models.py",
    "src/pelicanbench/fuzz_corpus.py",
    "src/pelicanbench/fuzzing.py",
    "src/pelicanbench/svg.py",
    "src/pelicanbench/render.py",
    "src/pelicanbench/io.py",
    "scripts/run_fuzz_corpus.py",
    "pyproject.toml",
    "uv.lock",
)
Outcome = Literal["rejected", "rendered", "render-rejected"]
Digest = Annotated[str, Field(pattern=r"^sha256:[0-9a-f]{64}$")]
Identifier = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]{0,63}$")]


class _Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class CorpusCase(_Record):
    id: Identifier
    sha256: Digest
    expected: Outcome


class CorpusManifest(_Record):
    schema_version: Literal["1.0.0"]
    origin: Literal["synthetic"]
    license: Literal["Apache-2.0"]
    cases: Annotated[list[CorpusCase], Field(min_length=1, max_length=MAX_CORPUS_CASES)]


class TargetIdentity(_Record):
    sources: dict[str, str]
    runtime: dict[str, str]


class ReductionSummary(_Record):
    status: Literal["complete", "budget-exhausted", "not-reproducible", "oracle-bound"]
    evaluations: Annotated[int, Field(ge=1, le=512)]
    final_reproduced: bool
    reduced: bool


class FailureReceipt(_Record):
    schema_version: Literal["1.0.0"]
    state: Literal["retained-failure"]
    case_id: Identifier
    mutation: Identifier
    expected: Outcome | None
    signature: Annotated[str, Field(min_length=1, max_length=512)]
    original_sha256: Digest
    candidate_sha256: Digest
    target: TargetIdentity
    reduction: ReductionSummary


@dataclass(frozen=True, slots=True)
class Observation:
    outcome: str
    exception_signature: str | None = None


@dataclass(frozen=True, slots=True)
class Reduction:
    candidate: str
    summary: ReductionSummary


Evaluator = Callable[[str], Observation]


def _digest(payload: bytes) -> str:
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def _read_bounded(path: Path, maximum: int) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("corpus and receipt inputs must be regular, nonsymlink files")
    with path.open("rb") as stream:
        payload = stream.read(maximum + 1)
    if len(payload) > maximum:
        raise ValueError("corpus or receipt input exceeds its byte limit")
    return payload


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _load_json(payload: bytes) -> object:
    return json.loads(payload.decode("utf-8"), object_pairs_hook=_unique_pairs)


def load_corpus(manifest_path: Path) -> tuple[str, tuple[tuple[CorpusCase, str], ...]]:
    """Verify the complete declared, bounded synthetic corpus before target calls."""
    payload = _read_bounded(manifest_path, MAX_MANIFEST_BYTES)
    manifest = CorpusManifest.model_validate(_load_json(payload))
    identifiers = [case.id for case in manifest.cases]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("duplicate corpus case id")
    declared = {f"{identifier}.svg" for identifier in identifiers}
    if declared != {path.name for path in manifest_path.parent.glob("*.svg")}:
        raise ValueError("manifest must declare every SVG in the corpus directory")
    cases: list[tuple[CorpusCase, str]] = []
    for case in manifest.cases:
        source = _read_bounded(manifest_path.parent / f"{case.id}.svg", MAX_INPUT_BYTES)
        if _digest(source) != case.sha256:
            raise ValueError("corpus content hash mismatch")
        cases.append((case, source.decode("utf-8")))
    return _digest(payload), tuple(cases)


def target_identity(root: Path) -> TargetIdentity:
    """Bind first-party target bytes, the dependency lock and observed runtimes."""
    for name in (
        "pelicanbench",
        "pelicanbench.models",
        "pelicanbench.fuzz_corpus",
        "pelicanbench.fuzzing",
        "pelicanbench.svg",
        "pelicanbench.render",
        "pelicanbench.io",
    ):
        loaded = getattr(sys.modules.get(name), "__file__", None)
        relative = (
            "src/" + name.replace(".", "/") + ("/__init__.py" if name == "pelicanbench" else ".py")
        )
        if loaded is None or Path(loaded).resolve() != (root / relative).resolve():
            raise ValueError("target root does not match loaded first-party modules")
    return TargetIdentity(
        sources={name: _digest((root / name).read_bytes()) for name in SOURCE_FILES},
        runtime={
            "python": platform.python_version(),
            "implementation": platform.python_implementation(),
            "cairo": cairocffi.cairo_version_string(),
            "system": platform.system(),
            "machine": platform.machine(),
            **{
                name: version(name)
                for name in ("cairosvg", "cairocffi", "defusedxml", "numpy", "pillow", "pydantic")
            },
        },
    )


def observe_svg(source: str) -> Observation:
    """Exercise the real source gate and canonical renderer without logging input."""
    component = "inspect"
    try:
        inspection = inspect_svg(source)
        if not inspection.valid:
            return Observation("rejected")
        component = "render"
        try:
            render_svg(source, inspection=inspection, size=128)
        except SVGRenderError:
            return Observation("render-rejected")
        return Observation("rendered")
    except Exception as error:
        # Messages can contain source text or paths. Keep only a stable class and
        # the deepest first-party frame; exact target bytes are bound separately.
        origin = "unknown"
        traceback = error.__traceback__
        while traceback is not None:
            code = traceback.tb_frame.f_code
            if "pelicanbench" in Path(code.co_filename).parts:
                origin = f"{Path(code.co_filename).name}:{code.co_name}:{traceback.tb_lineno}"
            traceback = traceback.tb_next
        error_class = f"{type(error).__module__}.{type(error).__qualname__}"
        return Observation("exception", f"{component}:{error_class}:{origin}")


def failure_signature(observation: Observation, expected: Outcome | None) -> str | None:
    if observation.exception_signature is not None:
        return observation.exception_signature
    if observation.outcome not in {"rejected", "rendered", "render-rejected"}:
        return f"invalid-observation:{observation.outcome}"
    if expected is not None and observation.outcome != expected:
        return f"expected:{expected}/observed:{observation.outcome}"
    return None


def minimize_failure(
    source: str, reproduces: Callable[[str], bool], *, max_evaluations: int = 64
) -> Reduction:
    """Delete Unicode character chunks while retaining the same failure signature.

    Reserve a final reproduction check. A complete result is deletion-1-minimal,
    not globally minimal or necessarily valid XML. Exhaustion and instability are
    explicit results, never evidence that the software passed.
    """
    if not 2 <= max_evaluations <= 512:
        raise ValueError("max_evaluations must be between 2 and 512")
    evaluations = 1
    if not reproduces(source):
        return Reduction(
            source,
            ReductionSummary(
                status="not-reproducible", evaluations=1, final_reproduced=False, reduced=False
            ),
        )
    candidate = source
    partitions = 2
    status: Literal["complete", "budget-exhausted", "not-reproducible"] = "complete"
    while candidate:
        chunk_size = max(1, (len(candidate) + partitions - 1) // partitions)
        changed = False
        for start in range(0, len(candidate), chunk_size):
            if evaluations >= max_evaluations - 1:
                status = "budget-exhausted"
                break
            proposal = candidate[:start] + candidate[start + chunk_size :]
            evaluations += 1
            if reproduces(proposal):
                candidate = proposal
                partitions = max(2, partitions - 1)
                changed = True
                break
        if status == "budget-exhausted":
            break
        if not changed:
            if partitions >= len(candidate):
                break
            partitions = min(len(candidate), partitions * 2)
    evaluations += 1
    final_reproduced = reproduces(candidate)
    if not final_reproduced:
        status = "not-reproducible"
    return Reduction(
        candidate,
        ReductionSummary(
            status=status,
            evaluations=evaluations,
            final_reproduced=final_reproduced,
            reduced=final_reproduced and candidate != source,
        ),
    )


def run_corpus_campaign(
    manifest_path: Path,
    output: Path,
    *,
    root: Path,
    cases: int = 130,
    seed: int = 20261216,
    max_minimization_evaluations: int = 64,
    mutations: tuple[tuple[str, Mutation], ...] = DEFAULT_MUTATIONS,
    evaluate: Evaluator | None = None,
) -> dict[str, object]:
    """Replay every seed, then bounded mutations, retaining the first failure."""
    if not 0 <= cases <= 10_000 or not mutations:
        raise ValueError("cases must be within [0,10000] and mutations must not be empty")
    if not 2 <= max_minimization_evaluations <= 512:
        raise ValueError("max_minimization_evaluations must be within [2,512]")
    if any(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", name) is None for name, _ in mutations):
        raise ValueError("mutation names must be safe identifiers")
    manifest_hash, corpus = load_corpus(manifest_path)
    identity = target_identity(root)
    output.mkdir(parents=True, exist_ok=False)
    evaluate = evaluate or observe_svg
    rng = random.Random(seed)  # nosec B311 # Reproducible public test inputs, not credentials.
    observations: list[dict[str, object]] = []
    report: dict[str, object] = {
        "schema_version": "1.0.0",
        "state": "running",
        "passed": False,
        "seed": seed,
        "corpus_sha256": manifest_hash,
        "corpus_cases": len(corpus),
        "generated_cases_requested": cases,
        "max_input_bytes": MAX_INPUT_BYTES,
        "max_minimization_evaluations": max_minimization_evaluations,
        "target": identity.model_dump(mode="json"),
        "observations": observations,
    }
    write_json(output / "campaign.json", report)
    failed = False
    for index in range(len(corpus) + cases):
        generated = index - len(corpus)
        case, source = corpus[index if generated < 0 else generated % len(corpus)]
        expected = case.expected if generated < 0 else None
        mutation = "corpus"
        if generated >= 0:
            mutation, mutate = mutations[generated % len(mutations)]
            source = mutate(source, random.Random(rng.getrandbits(64)))  # nosec B311
        if len(source.encode("utf-8")) > MAX_INPUT_BYTES:
            raise ValueError("generated input exceeds corpus byte limit")
        atomic_write_text(output / "active.svg", source)
        write_json(
            output / "active.json",
            {
                "index": index,
                "case_id": case.id,
                "mutation": mutation,
                "sha256": _digest(source.encode("utf-8")),
                "expected": expected,
            },
        )
        observation = evaluate(source)
        signature = failure_signature(observation, expected)
        observations.append(
            {
                "case_id": case.id,
                "mutation": mutation,
                "outcome": observation.outcome,
                "sha256": _digest(source.encode("utf-8")),
                "signature": signature,
            }
        )
        if signature is not None:
            failed = True
            failure_dir = output / "failure"
            failure_dir.mkdir()
            atomic_write_text(failure_dir / "original.svg", source)
            write_json(
                failure_dir / "failure.json",
                {
                    "state": "minimizing",
                    "signature": signature,
                    "original_sha256": _digest(source.encode("utf-8")),
                    "target": identity.model_dump(mode="json"),
                },
            )
            if observation.exception_signature is None:
                # The seed oracle belongs to these exact bytes. Deleting bytes
                # can make a valid seed malformed without preserving its bug.
                reproduced = failure_signature(evaluate(source), expected) == signature
                reduction = Reduction(
                    source,
                    ReductionSummary(
                        status="oracle-bound" if reproduced else "not-reproducible",
                        evaluations=1,
                        final_reproduced=reproduced,
                        reduced=False,
                    ),
                )
            else:
                reduction = minimize_failure(
                    source,
                    lambda candidate, expected=expected, signature=signature: (
                        failure_signature(evaluate(candidate), expected) == signature
                    ),
                    max_evaluations=max_minimization_evaluations,
                )
            atomic_write_text(failure_dir / "candidate.svg", reduction.candidate)
            receipt = FailureReceipt(
                schema_version="1.0.0",
                state="retained-failure",
                case_id=case.id,
                mutation=mutation,
                expected=expected,
                signature=signature,
                original_sha256=_digest(source.encode("utf-8")),
                candidate_sha256=_digest(reduction.candidate.encode("utf-8")),
                target=identity,
                reduction=reduction.summary,
            )
            write_json(failure_dir / "failure.json", receipt.model_dump(mode="json"))
            report["failure_receipt"] = "failure/failure.json"
            break
        write_json(output / "campaign.json", report)
    unchanged = target_identity(root) == identity
    report.update(
        state="stopped-on-failure" if failed else "completed",
        passed=not failed and unchanged,
        source_unchanged=unchanged,
        evaluated_cases=len(observations),
    )
    write_json(output / "campaign.json", report)
    return report


def replay_failure(
    receipt_path: Path, *, root: Path, evaluate: Evaluator | None = None
) -> dict[str, object]:
    """Verify the same signature twice for each retained input on the exact source."""
    receipt_payload = _read_bounded(receipt_path, MAX_MANIFEST_BYTES)
    receipt = FailureReceipt.model_validate(_load_json(receipt_payload))
    if receipt.signature.startswith("expected:") and (
        receipt.expected is None
        or receipt.signature
        not in {
            f"expected:{receipt.expected}/observed:{outcome}"
            for outcome in ("rendered", "rejected", "render-rejected")
            if outcome != receipt.expected
        }
        or receipt.original_sha256 != receipt.candidate_sha256
        or receipt.reduction.reduced
        or receipt.reduction.status not in {"oracle-bound", "not-reproducible"}
    ):
        raise ValueError("corpus oracle cannot be assigned to a reduced or inconsistent input")
    identity = target_identity(root)
    if receipt.target != identity:
        raise ValueError("replay target or runtime identity changed")
    evaluate = evaluate or observe_svg
    sources: list[str] = []
    for name, expected_hash in (
        ("original.svg", receipt.original_sha256),
        ("candidate.svg", receipt.candidate_sha256),
    ):
        payload = _read_bounded(receipt_path.parent / name, MAX_INPUT_BYTES)
        if _digest(payload) != expected_hash:
            raise ValueError("failure input content hash mismatch")
        sources.append(payload.decode("utf-8"))
    signatures = [
        failure_signature(evaluate(source), receipt.expected)
        for source in sources
        for _ in range(2)
    ]
    unchanged = target_identity(root) == identity
    return {
        "schema_version": "1.0.0",
        "reproduced": unchanged and all(value == receipt.signature for value in signatures),
        "source_unchanged": unchanged,
        "observed_signatures": signatures,
        "receipt_sha256": _digest(receipt_payload),
        "target": identity.model_dump(mode="json"),
    }
