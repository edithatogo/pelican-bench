from __future__ import annotations

import json
import shutil
import subprocess
import sys
import textwrap
from dataclasses import replace
from pathlib import Path

import pytest

from pelicanbench import fuzz_corpus
from pelicanbench.fuzz_corpus import (
    Observation,
    TargetIdentity,
    failure_signature,
    load_corpus,
    minimize_failure,
    observe_svg,
    replay_failure,
    run_corpus_campaign,
)
from pelicanbench.render import SVGRenderError
from pelicanbench.svg import SVGInspection


def _copy_corpus(root: Path, destination: Path) -> Path:
    shutil.copytree(root / "benchmark/fixtures/fuzz-corpus", destination)
    return destination / "manifest.json"


def test_public_corpus_and_seeded_campaign_are_reproducible(root: Path, tmp_path: Path) -> None:
    manifest = root / "benchmark/fixtures/fuzz-corpus/manifest.json"
    _, cases = load_corpus(manifest)
    assert len(cases) == 8
    assert {case.expected for case, _ in cases} == {"rendered", "rejected"}
    reports = [
        run_corpus_campaign(manifest, tmp_path / name, root=root, cases=26, seed=17)
        for name in ("a", "b")
    ]
    assert reports[0] == reports[1]
    assert reports[0]["passed"] is True
    assert reports[0]["source_unchanged"] is True
    assert reports[0]["evaluated_cases"] == 34
    assert reports[0]["state"] == "completed"
    retained = json.loads((tmp_path / "a/campaign.json").read_text())
    assert retained == reports[0]
    assert len({item["mutation"] for item in retained["observations"]}) == 14


@pytest.mark.parametrize(
    "damage",
    [
        "digest",
        "extra",
        "escape",
        "duplicate",
        "unknown",
        "large",
        "json-duplicate",
        "symlink",
        "missing",
        "non-utf8",
        "empty",
        "private",
        "wrong-type",
    ],
)
def test_invalid_corpus_fails_before_any_target_call(
    root: Path, tmp_path: Path, damage: str
) -> None:
    manifest = _copy_corpus(root, tmp_path / "corpus")
    payload = json.loads(manifest.read_text())
    source = manifest.parent / "simple-shapes.svg"
    if damage == "digest":
        source.write_text("changed")
    elif damage == "extra":
        (manifest.parent / "undeclared.svg").write_text("<svg/>")
    elif damage == "escape":
        payload["cases"][0]["id"] = "../escape"
    elif damage == "duplicate":
        payload["cases"].append(payload["cases"][0])
    elif damage == "unknown":
        payload["execute"] = "untrusted command"
    elif damage == "large":
        source.write_bytes(b"a" * (fuzz_corpus.MAX_INPUT_BYTES + 1))
    elif damage == "symlink":
        source.unlink()
        source.symlink_to(root / "benchmark/fixtures/fuzz-corpus/simple-shapes.svg")
    elif damage == "missing":
        source.unlink()
    elif damage == "non-utf8":
        source.write_bytes(b"\xff")
        payload["cases"][0]["sha256"] = fuzz_corpus._digest(b"\xff")
    elif damage == "empty":
        payload["cases"] = []
    elif damage == "private":
        payload["origin"] = "private-source"
    elif damage == "wrong-type":
        payload["cases"][0]["expected"] = True
    if damage == "json-duplicate":
        manifest.write_text('{"origin": "synthetic", "origin": "private"}')
    else:
        manifest.write_text(json.dumps(payload))

    def forbidden_call(_source: str) -> Observation:
        pytest.fail("invalid corpus reached the SVG target")

    with pytest.raises(ValueError):
        run_corpus_campaign(manifest, tmp_path / "output", root=root, evaluate=forbidden_call)
    assert not (tmp_path / "output").exists()


def test_delta_reduction_is_deterministic_and_preserves_unicode_trigger() -> None:
    source = "unrelated 🐦 prefix é! unrelated suffix"

    def predicate(text: str) -> bool:
        return "é!" in text

    first = minimize_failure(source, predicate, max_evaluations=128)
    second = minimize_failure(source, predicate, max_evaluations=128)
    assert first == second
    assert first.candidate == "é!"
    assert first.candidate.encode("utf-8").decode("utf-8") == "é!"
    assert first.summary.status == "complete"
    assert first.summary.final_reproduced
    assert first.summary.reduced
    assert first.summary.evaluations <= 128
    assert all(not predicate(first.candidate[:i] + first.candidate[i + 1 :]) for i in range(2))


def test_budget_exhaustion_and_instability_never_claim_complete_reduction() -> None:
    limited = minimize_failure(
        "prefix TRIGGER suffix", lambda text: "TRIGGER" in text, max_evaluations=2
    )
    assert limited.summary.status == "budget-exhausted"
    assert limited.summary.evaluations == 2
    assert limited.summary.final_reproduced
    assert not limited.summary.reduced

    missing = minimize_failure("no fault", lambda _text: False)
    assert missing.summary.status == "not-reproducible"
    assert missing.summary.evaluations == 1
    assert not missing.summary.final_reproduced

    replies = iter([True, False])
    unstable = minimize_failure("fault", lambda _text: next(replies), max_evaluations=2)
    assert unstable.summary.status == "not-reproducible"
    assert not unstable.summary.final_reproduced
    assert not unstable.summary.reduced
    empty = minimize_failure("", lambda text: text == "")
    assert empty.summary.status == "complete"
    assert empty.summary.evaluations == 2


@pytest.mark.parametrize("budget", [0, 1, 513])
def test_invalid_reduction_budget_is_rejected(budget: int) -> None:
    with pytest.raises(ValueError, match="max_evaluations"):
        minimize_failure("input", lambda _text: True, max_evaluations=budget)


def test_target_exceptions_use_a_signature_without_source_or_exception_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failing_inspection(_source: str) -> None:
        raise RuntimeError("PRIVATE_SOURCE_SENTINEL")

    monkeypatch.setattr(fuzz_corpus, "inspect_svg", failing_inspection)
    observation = observe_svg("PRIVATE_SOURCE_SENTINEL")
    assert observation.outcome == "exception"
    assert observation.exception_signature is not None
    assert observation.exception_signature.startswith("inspect:builtins.RuntimeError:")
    assert "PRIVATE_SOURCE_SENTINEL" not in observation.exception_signature
    assert failure_signature(observation, None) == observation.exception_signature
    assert (
        failure_signature(Observation("unrecognized"), None) == "invalid-observation:unrecognized"
    )


@pytest.mark.parametrize("error", [SVGRenderError("expected"), RuntimeError("unexpected")])
def test_renderer_rejections_and_unhandled_failures_remain_distinct(
    monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    def fail_render(*_args: object, **_kwargs: object) -> None:
        raise error

    monkeypatch.setattr(fuzz_corpus, "render_svg", fail_render)
    observation = observe_svg('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"/>')
    if isinstance(error, SVGRenderError):
        assert observation == Observation("render-rejected")
    else:
        assert observation.outcome == "exception"
        assert observation.exception_signature is not None
        assert observation.exception_signature.startswith("render:builtins.RuntimeError:")


def test_failure_retention_replay_fixity_and_impossible_reproduction(
    root: Path, tmp_path: Path
) -> None:
    def faulty_target(source: str) -> Observation:
        return Observation("render-rejected" if "circle" in source else "rendered")

    output = tmp_path / "fault"
    report = run_corpus_campaign(
        root / "benchmark/fixtures/fuzz-corpus/manifest.json",
        output,
        root=root,
        cases=0,
        evaluate=faulty_target,
        max_minimization_evaluations=128,
    )
    assert report["passed"] is False
    assert report["state"] == "stopped-on-failure"
    assert report["evaluated_cases"] == 1
    receipt_path = output / "failure/failure.json"
    receipt = json.loads(receipt_path.read_text())
    assert receipt["reduction"]["final_reproduced"] is True
    assert receipt["reduction"]["status"] == "oracle-bound"
    assert receipt["reduction"]["reduced"] is False
    assert (output / "failure/original.svg").read_bytes() == (
        root / "benchmark/fixtures/fuzz-corpus/simple-shapes.svg"
    ).read_bytes()
    assert (output / "failure/candidate.svg").read_bytes() == (
        output / "failure/original.svg"
    ).read_bytes()
    assert replay_failure(receipt_path, root=root, evaluate=faulty_target)["reproduced"] is True
    assert (
        replay_failure(receipt_path, root=root, evaluate=lambda _: Observation("rendered"))[
            "reproduced"
        ]
        is False
    )

    candidate_path = output / "failure/candidate.svg"
    candidate = candidate_path.read_bytes()
    candidate_path.write_bytes(candidate + b"changed")
    with pytest.raises(ValueError, match="content hash"):
        replay_failure(receipt_path, root=root, evaluate=faulty_target)
    candidate_path.write_bytes(candidate)
    receipt["target"]["runtime"]["python"] = "0.0.0"
    receipt_path.write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match="identity changed"):
        replay_failure(receipt_path, root=root, evaluate=faulty_target)


def test_rejected_valid_seed_does_not_reduce_to_unrelated_malformed_input(
    root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = (root / "benchmark/fixtures/fuzz-corpus/simple-shapes.svg").read_text()
    real_inspect = fuzz_corpus.inspect_svg
    assert real_inspect(original).valid
    inspected: list[str] = []

    def reject_valid_input(source: str) -> SVGInspection:
        inspected.append(source)
        checked = real_inspect(source)
        return replace(checked, valid=False, errors=("controlled rejection fault",))

    monkeypatch.setattr(fuzz_corpus, "inspect_svg", reject_valid_input)
    output = tmp_path / "rejection-fault"
    report = run_corpus_campaign(
        root / "benchmark/fixtures/fuzz-corpus/manifest.json", output, root=root, cases=0
    )
    assert report["passed"] is False
    assert inspected == [original, original]
    assert (output / "failure/candidate.svg").read_text() == original
    receipt = json.loads((output / "failure/failure.json").read_text())
    assert receipt["signature"] == "expected:rendered/observed:rejected"
    assert receipt["reduction"] == {
        "status": "oracle-bound",
        "evaluations": 1,
        "final_reproduced": True,
        "reduced": False,
    }
    # A forged receipt cannot extend the original seed oracle to empty bytes,
    # even though both inputs now produce the same rejection under this fault.
    candidate = output / "failure/candidate.svg"
    candidate.write_text("")
    receipt["candidate_sha256"] = fuzz_corpus._digest(b"")
    receipt_path = output / "failure/failure.json"
    receipt_path.write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match="oracle"):
        replay_failure(receipt_path, root=root)
    assert inspected == [original, original]


def test_unexpected_exception_is_reduced_without_accepting_a_different_failure(
    root: Path, tmp_path: Path
) -> None:
    def faulty_target(source: str) -> Observation:
        return Observation(
            "exception",
            "controlled:circle-fault" if "circle" in source else "controlled:other-fault",
        )

    output = tmp_path / "unexpected-exception"
    report = run_corpus_campaign(
        root / "benchmark/fixtures/fuzz-corpus/manifest.json",
        output,
        root=root,
        cases=0,
        evaluate=faulty_target,
        max_minimization_evaluations=128,
    )
    assert report["passed"] is False
    assert (output / "failure/candidate.svg").read_text() == "circle"
    receipt = json.loads((output / "failure/failure.json").read_text())
    assert receipt["signature"] == "controlled:circle-fault"
    assert receipt["reduction"]["status"] == "complete"
    assert receipt["reduction"]["reduced"] is True
    assert (
        replay_failure(output / "failure/failure.json", root=root, evaluate=faulty_target)[
            "reproduced"
        ]
        is True
    )


def test_identity_includes_package_initialization_and_rejects_unloaded_root(
    root: Path, tmp_path: Path
) -> None:
    identity = fuzz_corpus.target_identity(root)
    assert "src/pelicanbench/__init__.py" in identity.sources
    with pytest.raises(ValueError, match="loaded first-party"):
        fuzz_corpus.target_identity(tmp_path)


def test_package_model_file_drift_is_detected_in_an_isolated_checkout(
    root: Path, tmp_path: Path
) -> None:
    copied_root = tmp_path / "checkout"
    for name in {*fuzz_corpus.SOURCE_FILES, "src/pelicanbench/models.py"}:
        destination = copied_root / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((root / name).read_bytes())
    corpus = copied_root / "benchmark/fixtures/fuzz-corpus"
    shutil.copytree(root / "benchmark/fixtures/fuzz-corpus", corpus)
    probe = copied_root / "drift_probe.py"
    probe.write_text(
        textwrap.dedent("""\
        import hashlib
        import json
        import sys
        from pathlib import Path

        root = Path(__file__).resolve().parent
        sys.path.insert(0, str(root / "src"))
        from pelicanbench.fuzz_corpus import observe_svg, run_corpus_campaign

        manifest = root / "benchmark/fixtures/fuzz-corpus/manifest.json"
        models = root / "src/pelicanbench/models.py"
        before = models.read_bytes()
        baseline = run_corpus_campaign(manifest, root / "baseline", root=root, cases=0)
        changed = False

        def observe_with_drift(source):
            global changed
            if not changed:
                models.write_bytes(before + b"\\n# isolated source drift witness\\n")
                changed = True
            return observe_svg(source)

        drift = run_corpus_campaign(
            manifest, root / "drift", root=root, cases=0, evaluate=observe_with_drift
        )
        print(json.dumps({
            "baseline_passed": baseline["passed"],
            "model_bound": "src/pelicanbench/models.py" in baseline["target"]["sources"],
            "drift_passed": drift["passed"],
            "source_unchanged": drift["source_unchanged"],
            "before_sha256": hashlib.sha256(before).hexdigest(),
            "after_sha256": hashlib.sha256(models.read_bytes()).hexdigest(),
        }))
    """)
    )
    result = subprocess.run(
        [sys.executable, "-I", str(probe)],
        cwd=copied_root,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["baseline_passed"] is True
    assert report["before_sha256"] != report["after_sha256"]
    assert report["drift_passed"] is False, report
    assert report["source_unchanged"] is False
    assert report["model_bound"] is True


def test_replay_receipt_hash_describes_the_validated_snapshot(root: Path, tmp_path: Path) -> None:
    def faulty_target(_source: str) -> Observation:
        return Observation("render-rejected")

    output = tmp_path / "receipt-snapshot"
    run_corpus_campaign(
        root / "benchmark/fixtures/fuzz-corpus/manifest.json",
        output,
        root=root,
        cases=0,
        evaluate=faulty_target,
    )
    receipt = output / "failure/failure.json"
    original_digest = fuzz_corpus._digest(receipt.read_bytes())

    def replace_receipt_during_evaluation(_source: str) -> Observation:
        receipt.write_bytes(b"unrelated replacement" * 4096)
        return Observation("render-rejected")

    replay = replay_failure(receipt, root=root, evaluate=replace_receipt_during_evaluation)
    assert replay["reproduced"] is True
    assert replay["receipt_sha256"] == original_digest
    assert replay["receipt_sha256"] != fuzz_corpus._digest(receipt.read_bytes())


def test_source_change_during_campaign_is_failure(
    root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = fuzz_corpus.target_identity(root)
    changed = TargetIdentity(
        sources={**original.sources, "new-file": "changed"}, runtime=original.runtime
    )
    replies = iter([original, changed])
    monkeypatch.setattr(fuzz_corpus, "target_identity", lambda _root: next(replies))
    report = run_corpus_campaign(
        root / "benchmark/fixtures/fuzz-corpus/manifest.json",
        tmp_path / "drift",
        root=root,
        cases=0,
    )
    assert report["passed"] is False
    assert report["source_unchanged"] is False


def test_existing_output_is_never_overwritten(root: Path, tmp_path: Path) -> None:
    marker = tmp_path / "keep.txt"
    marker.write_text("retain this evidence")
    with pytest.raises(FileExistsError):
        run_corpus_campaign(
            root / "benchmark/fixtures/fuzz-corpus/manifest.json", tmp_path, root=root
        )
    assert marker.read_text() == "retain this evidence"


def test_cli_native_failure_and_exact_replay(root: Path, tmp_path: Path) -> None:
    manifest = _copy_corpus(root, tmp_path / "deliberate-negative-control")
    payload = json.loads(manifest.read_text())
    # Deliberately wrong oracle for an unchanged valid input: the actual target
    # must report the mismatch, retain it and exit nonzero.
    payload["cases"][0]["expected"] = "rejected"
    manifest.write_text(json.dumps(payload))
    output = tmp_path / "failed-campaign"
    command = [sys.executable, str(root / "scripts/run_fuzz_corpus.py")]
    run = subprocess.run(
        [*command, "--corpus", str(manifest), "--output", str(output), "--cases", "0"],
        cwd=root,
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert run.returncode == 1, run.stderr
    assert json.loads(run.stdout)["success"] is False
    assert "<svg" not in run.stdout + run.stderr
    receipt = output / "failure/failure.json"
    assert json.loads(receipt.read_text())["signature"] == "expected:rejected/observed:rendered"
    replay = subprocess.run(
        [*command, "--replay", str(receipt), "--output", str(tmp_path / "replay")],
        cwd=root,
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert replay.returncode == 0, replay.stderr
    assert json.loads((tmp_path / "replay/replay.json").read_text())["reproduced"] is True


def test_cli_invalid_manifest_returns_sanitized_failure(root: Path, tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    manifest.write_text("PRIVATE_SOURCE_SENTINEL")
    run = subprocess.run(
        [
            sys.executable,
            str(root / "scripts/run_fuzz_corpus.py"),
            "--corpus",
            str(manifest),
            "--output",
            str(tmp_path / "invalid"),
        ],
        cwd=root,
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert run.returncode == 2
    assert json.loads(run.stderr) == {"error_type": "JSONDecodeError", "success": False}
    assert "PRIVATE_SOURCE_SENTINEL" not in run.stdout + run.stderr
