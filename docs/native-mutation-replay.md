# Bounded native mutation replay

The native mutmut ledger records child-process exits. Exit 1 alone does not
identify the assertion that failed: an exception during pytest cleanup can
also produce that exit. This diagnostic retains the original ledger and adds
per-invocation evidence at the pinned mutmut 3.7.0 `PytestRunner.execute_pytest`
boundary. The wrapper exists only inside the separate replay process.

## Run a bounded replay

Use the locked development and mutation extras described in
[getting started](getting-started.md). Initialize the pinned submodule and use
a clean, committed checkout for a revision-bound qualification. Local development
may use staged working files; the receipt then reports the dirty checkout and
hashes the actual tracked bytes instead of presenting them as the committed tree.

```bash
python scripts/replay_native_mutants.py \
  --root . \
  --output artifacts/native-replay \
  --workspace-parent /tmp/pelican-native-replay \
  --repetitions 3 \
  --budget-seconds 900
```

Each repetition uses a new disposable workspace, the existing native workspace
launcher, one native child at a time and `PYTHONHASHSEED=0`. Native coverage,
statistics, clean tests, forced-failure control and duration-based test ordering
remain active. The diagnostic does not pin measured durations or infer that the
test order is identical across repetitions. It retains actual selected order.

For exact keys in the configured module list, the launcher instruments only
their modules. Other source files remain available unchanged to the same test
suite. The native ledger then contains generated entries for those modules.
Full campaigns, pattern selectors and unmapped requests keep the original
instrumentation scope.

The default selection is exactly these three previously observed keys:

| Mutant | Generated change | Relevant test contract |
| --- | --- | --- |
| `pelicanbench.adapters.xǁCallableAdapterǁgenerate__mutmut_2` | Pass `None` instead of the task to the callable | Assert the exact task object and seed forwarded to the callable. |
| `pelicanbench.adapters.xǁOpenAICompatibleAdapterǁgenerate__mutmut_101` | Change the type-name string passed to `typing.cast` | Retain this runtime no-op as a control; `typing.cast` returns its second argument at runtime. |
| `pelicanbench.adapters.xǁOpenAICompatibleAdapterǁgenerate__mutmut_185` | Change the returned `http_status` metadata key | Assert the observed response status under the public metadata key. |

These descriptions refer to the inspected generated bodies that motivated the
selection. Native names are not stable semantic identifiers across source or
engine changes. Review each retained generated function before transferring a
description or expected outcome to a later revision.

An explicit `--mutant` option may be repeated for one to eight unique exact
generated names. Patterns and empty selections are rejected. Repetitions are
limited to one through three and the execution budget to 900 seconds. The
subprocess group is stopped on timeout or an eight MiB log limit. Existing output
directories are refused. Disposable copies are removed after compact evidence
has been collected; no prior receipt or ledger is overwritten.

## Qualification rules

A repetition first needs a passing native clean baseline. The witness binds
the imported generated module, its SHA-256, the generated function text and the
executed function's structural code fingerprint. It records actual selected test
files and their hashes, test-call outcomes, generated-body call counts, warnings,
collection errors and setup/teardown failures. Code fingerprints include constants,
bytecode, arguments, names, source positions and exception tables; their encoding
does not depend on marshal object-sharing references.

The witness is finalized after `pytest.main` returns or raises, including its
post-session cleanup. Recording only `pytest_sessionfinish` would miss exceptions
raised later by `pytest_unconfigure`.

| Observation | Diagnostic classification |
| --- | --- |
| Passing baseline; native, returned pytest and session exits all 1; a failing test call entered the verified generated body; no infrastructure failure | `killed` |
| Passing baseline; native, returned pytest and session exits all 0; passing or skipped calls include the verified generated body | `survived` |
| Missing or failed baseline evidence | `baseline-failed` |
| Missing body/import evidence, truncated witness, collection/setup/teardown failure or raised cleanup exception | `infrastructure-error` |
| Other native exits or disagreement with the actual pytest outcome | `unqualified-native-outcome` |

The diagnostic exits unsuccessfully for an unqualified repetition, incomplete
execution, changed source inputs, unbound test inputs, unexpected executed mutant,
or differing outcomes across the requested repetitions. It stops after the first
unqualified repetition and preserves the available evidence. A single requested
repetition cannot establish repeatability beyond that observation.

A witnessed failure establishes that the failing test call executed the generated
body. It does not, by itself, prove that the mutation caused every failure. Native
fail-fast behavior also means tests after the first failure may remain unexecuted.
Profiling observes the pytest call thread; a target exercised only in another
thread cannot qualify through this witness. Missing observations remain failures
of qualification.

## Retained evidence and limits

`receipt.json` binds the tracked working-tree inventory, available Git revision,
Python and installed packages, request limits, each repetition and all retained
artifact hashes. Per repetition, the artifact retains:

- Original native `.py.meta` ledgers and statistics, including unselected entries.
- The generated target module and exact selected function bodies.
- Clean-baseline and per-mutant witnesses, including failure text and cleanup errors.
- The native subprocess log, exit status, elapsed time and any timeout/output-limit flag.
- The derived mutation coverage configuration; canonical input hashes are checked
  against the source inventory.

`full_campaign` is always false. Unselected native entries are not tested outcomes,
and none are added to a mutation score. This is a bounded E2 engineering diagnostic,
not a replacement for the full native campaign or independent scientific
reproduction. Earlier same-tree outcome differences remain unadjudicated until
evidence supports an attribution; the new witness cannot reconstruct missing
historical per-mutant failures.

## Miniature controls

```bash
python -m pytest tests/unit/test_native_mutation_replay.py \
  tests/unit/test_adapter_mocking.py
```

The miniature native controls run a genuine changed arithmetic body, a runtime
no-op type-string mutation, and that same no-op with an injected cleanup error.
The cleanup control retains native exit 1 while requiring the diagnostic to reject
the result: all test calls passed and cleanup raised afterward. These native
controls require POSIX and the mutation extra. They explicitly skip inside an
existing mutmut process to avoid nesting campaigns; the dedicated diagnostic
environment runs them directly.


## Accepted retained discrepancies (amendment 012)

Dylan approved accepting and refreezing the three retained native mutation discrepancies (the `DEFAULT_MUTANTS` in `scripts/replay_native_mutants.py`). Their repeatable `unqualified-native-outcome` classification is accepted for exactly those three mutants and recorded as `accepted_discrepancies` in the replay receipt; any other mutant, or a baseline/infrastructure failure, still fails the replay. This supersedes the r11 freeze for this acceptance rule only.
