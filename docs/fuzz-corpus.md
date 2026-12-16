# SVG fuzz corpus and failure replay

The [public synthetic corpus](../benchmark/fixtures/fuzz-corpus/manifest.json)
adds repeatable parser and renderer regression inputs to the existing mutation
fuzzer. It contains four accepted controls covering shapes, transforms,
gradients/clipping and Unicode metadata, and four rejected controls covering an
event handler, external image, entity declaration and malformed XML. All eight
inputs are original synthetic test material under the project licence. They do
not contain benchmark challenges, historical images or private provider outputs.

The [runner](../scripts/run_fuzz_corpus.py) verifies the entire manifest before
calling the SVG target. The schema rejects unknown fields and duplicate JSON
keys. IDs cannot contain paths; files must be regular, nonsymlink UTF-8 inputs
with the declared SHA-256. Every SVG in the directory must be declared. Inputs
and manifest are limited to 64 KiB each, with at most 32 seed inputs.

## Run a campaign

Use the locked development environment from [getting started](getting-started.md)
and a new output directory for every attempt:

```bash
timeout --kill-after=5s 180s python scripts/run_fuzz_corpus.py \
  --corpus benchmark/fixtures/fuzz-corpus/manifest.json \
  --output artifacts/assurance-depth/corpus \
  --cases 130 --seed 20261216 --max-minimization-evaluations 64
```

The runner first replays every seed against its expected outcome, then applies
the existing thirteen mutation families round-robin across the seed inputs.
The campaign seed controls mutation randomness. Generated inputs are checked for
unhandled target exceptions; ordinary source or renderer rejection remains a
valid outcome. A seed's declared rejection becoming acceptance is a regression.
The seed manifest is the reviewed oracle; an arbitrary replacement manifest is
not an independent safety authority.

`campaign.json` records input digests, outcomes, seed, source hashes, dependency
lock, observed Python/package/Cairo versions and completion status. The initial
report has `passed: false`; only a completed campaign with unchanged source can
pass. The supplied source root must match the actually loaded first-party
modules, including package initialization. Existing output directories are
refused. `active.svg` and `active.json` identify the last input dispatched to the
target if the process is interrupted. They are diagnostic artifacts, not a
completed campaign receipt.

The configured evaluation count is bounded, but calls execute in the campaign
process. The external `timeout` is therefore required for the Linux CI command:
the runner does not claim an interruptible per-case deadline, an RSS limit,
native sandboxing or a guarantee that arbitrary native renderer code returns.
The Actions job also retains its overall deadline and uploads artifacts on
failure. Other platforms need an equivalent process deadline before unattended
use. Runtime version observations are not digests of every native library build
and do not establish a hermetic execution environment.

## Retain and minimize a failure

The first seed mismatch or unexpected target exception fails the campaign and
stops further generated cases. Before reduction starts, the runner saves
`failure/original.svg` and a pending `failure.json`. Exception signatures include
the inspection/rendering stage, exception class and first-party origin. Raw
exception messages and SVG text are excluded from console output and JSON
observations.

Expected outcomes belong to the exact corpus input. A seed mismatch is therefore
retained unchanged; deleting bytes could turn a valid input into malformed XML
and preserve a superficially similar mismatch without retaining its defect.
Unexpected exceptions can be reduced by deleting Unicode character chunks only
when the same exception signature remains. The bounded reducer reserves an
evaluation to confirm the final candidate. `candidate.svg` and the completed
`failure.json` retain both digests and one of four states:

| State | Meaning |
| --- | --- |
| `oracle-bound` | A corpus outcome mismatch was rechecked and retained unchanged because its expected outcome belongs to the exact original bytes. |
| `complete` | The exception signature still reproduces and no single character deletion retained it in this reduction. This is not a proof of the globally smallest input. |
| `budget-exhausted` | The evaluation limit stopped reduction. The retained candidate was rechecked, but minimality is not established. |
| `not-reproducible` | The original or final reproduction check failed. The candidate cannot be claimed as a verified reduction. |

Every original campaign failure remains a failure in all four states. Reduction
does not convert it into a passing test. An exception-preserving candidate can be
malformed XML; it is not assigned a seed's acceptance oracle. An interrupted
pending receipt cannot pass the completed failure-replay schema.

## Replay a retained failure

```bash
timeout --kill-after=5s 180s python scripts/run_fuzz_corpus.py \
  --replay artifacts/assurance-depth/corpus/failure/failure.json \
  --output artifacts/fuzz-replay
```

Replay verifies original and candidate digests, requires the recorded target
source and observed runtimes, and checks the expected signature twice for each
input. Corpus outcome mismatches must retain identical original and candidate
digests; a replacement receipt cannot assign that oracle to reduced bytes. The
reported receipt digest identifies the bounded snapshot actually validated.
Changed source/runtime or corrupted inputs are refused. A missing or
different signature returns `reproduced: false` and a failing exit status.
A successful replay exits zero because the saved reproduction is verified; it
does not mean the underlying defect is fixed. The original campaign remains
failed. Target hashes are checked again after replay to detect concurrent edits.

After a repair, add a reviewed regression input with the intended safe outcome
and a new manifest digest. Run it as a new corpus campaign against the repaired
source. Historical failure receipts keep their original source bindings.

## Scope and evidence

[The contract tests](../tests/test_fuzz_corpus.py) exercise the real target and CLI,
including a deliberately wrong seed oracle that must fail, retained-input replay,
hash and source drift rejection, malicious manifests, reduction exhaustion,
unstable predicates, oracle-preserving retention and console redaction.
Controlled failure witnesses are labelled test controls, not newly discovered
production vulnerabilities.

Only vetted synthetic corpus inputs belong in the public Actions lane. Failure
artifacts intentionally retain source bytes for reproduction; the runner neither
uploads data itself nor establishes rights to arbitrary replacement inputs.
This work adds deterministic regression retention and bounded minimization.
It does not add an evolving corpus, native edge instrumentation, OSS-Fuzz
enrolment, external adversarial validation or scientific release qualification.
