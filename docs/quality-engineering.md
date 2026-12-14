# Quality engineering and constrained-environment verification

PelicanBench uses two complementary quality layers. Repository-native checks run with the
Python standard library and the benchmark's runtime dependencies. Authoritative third-party
checks run in CI when their executables are available. A missing executable is recorded as
`deferred-to-ci`; it is never converted into a passing result.

## Mandatory test taxonomy

Every release candidate executes eleven independently failing lanes:

1. unit tests;
2. integration tests;
3. end-to-end tests;
4. property and invariant tests;
5. mutation sentinels;
6. edge and boundary tests;
7. deterministic simulation tests;
8. consumer-driven contract tests;
9. metamorphic tests;
10. agent tests; and
11. bounded autonomous-agent tests.

`scripts/run_test_matrix.py` gives every lane a bounded execution budget and writes a
machine-readable receipt. The full suite separately enforces at least 90% branch-aware
coverage. The coverage total weights executable lines and branch arcs, matching
`coverage.py`; it does not average line and branch percentages.

The ordinary CI, nightly and release harnesses run these independent lanes. The separate
eleven-job taxonomy workflow is available on demand for diagnosis; it does not repeat every
category on each pull request. Each category retains its own exit status, timeout and receipt.

## Repository-native floor

The dependency-free checks include:

- Python parsing and byte-code compilation;
- wildcard, unused-import, bare-exception and mutable-default detection;
- public API annotation checks;
- dynamic-code and unsafe subprocess checks;
- explicit network-timeout checks;
- JSON, JSONL, TOML and workflow validation;
- immutable GitHub Action pin validation;
- terminology, unsupported maturity-claim and placeholder checks;
- five mandatory source-level mutation sentinels;
- contract, candidate, empirical-NLP and assurance validation; and
- deterministic task, pilot, publication, SBOM and run-manifest replay.

These checks are deliberately narrower than Ruff, ty, basedpyright, Vale, Hypothesis and
mutmut. Their receipt states that limitation.

## CI-only authoritative tools

The CI configuration fails closed on:

```text
ruff check
ruff format --check
ty check src/pelicanbench
basedpyright (strict checks for adapters.py and verification.py)
basedpyright public API type completeness >= 90%
Vale prose linting
Hypothesis property tests
mutmut scheduled mutation campaign
Codecov project and patch thresholds
```

Ruff currently excludes `calibration_ops.py`, `campaign.py`, `coercion.py`,
`design_assurance.py`, `judge_firewall.py`, `protocol.py` and `scoring.py`, as declared
in `pyproject.toml`. These are exceptions to the lint/format scope, not evidence of a
repository-wide Ruff pass. The whole-source ty check and the targeted strict basedpyright
checks have different scopes. Retire exceptions when the affected module is qualified.

Project dependencies come from `uv sync --locked`. The installed-wheel job builds and
tests the noneditable distribution from outside the repository, including the public SVG
fixture and renderer. Its result complements the source-checkout harness.

Codecov requires 90% project and patch coverage. Renovate is configured with immutable
GitHub Action digests, vulnerability alerts, minimum release age, dependency grouping and
reviewed major updates.

The read-only merge-conflict observer wakes after the main CI workflow completes, after
relevant PR or base-branch changes, and on its daily catch-up schedule. It does not subscribe
to every workflow's requested and completed events. Its status is separate from code and
benchmark validation.

## Evidence interpretation

A local `HARNESS_OK` demonstrates E2 fixture evidence for the checks that actually ran.
It does not establish that absent third-party tools passed, that remote CI is operational,
or that the benchmark is empirically calibrated. E3 requires prospective model and human
calibration evidence. E4 requires reproduction in an independently controlled environment.

The known Renovate workflow is a read-only configuration validation caller, not
a second scheduled dependency updater. Hosted provider activity and current
manager coverage must be evidenced separately; no competing Dependabot config.
The shared validator is pinned, and any change to its caller shape requires
review with the local repository-contract tests. See T12/#84.
