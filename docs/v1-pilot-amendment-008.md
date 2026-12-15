# V1 protocol amendment 008: bounded execution and diagnostic corrections

Recorded 15 December 2026 after main
`9560ca732ac055e0c0d1867c717c39feccc5116f`, before the supplementary model run.

## Scope and compatibility

This amendment records `PB-PROTOCOL-2026.08-r8`. The complete r7 lock remains in
`benchmark/protocol/archive/v1-study-lock-r7.json`. The 113 candidate prompts,
81 scenarios, nine canary tasks, seven-model prospective panel, normative SVG
weights and candidate task commitment remain unchanged. The governed human
protocol and D044 T14 frozen package are preserved byte-for-byte.

Review reproduced errors in diagnostic calculations: reversed pair presentation
was treated as a different comparison; repeat votes by one rater could manufacture
agreement; singleton items distorted chance marginals; unreplicated measurements
could receive perfect reliability; and unordered trajectory events changed the
reported improvement. These are correctness changes to diagnostics, not a new
calibrated score. Historical receipts remain retained. Any future comparison using
these diagnostics must identify its implementation revision and recalculate both
arms under the same revision. Insufficient evidence now fails explicitly.

The task generator also rejects non-Boolean public flags rather than treating the
string `false` as public. Valid committed task definitions remain byte-identical.

## Supplementary CPU canary

The owner requested GitHub Actions. A separate, fixed local CPU candidate uses the
official Qwen3-4B Q4_K_M GGUF, immutable weight and llama.cpp release hashes,
verified licences, a loopback-only server and nine unchanged public canary tasks.
The maximum is nine requests and 18,432 generated tokens, with no provider key,
provider charge, paid hardware, remote model code or automatic eligibility change.
The runtime, workflow, model definition, profile and runbook are locked before
execution. This candidate is not substituted into the prospective panel and is
not labelled as a first-party Hermes adapter.

All attempted cells, including timeouts, invalid SVGs and rendering failures, are
retained and verified. A successful workflow means the evidence contract passed;
technical model qualification is reported separately. A single small quantised
model run cannot establish empirical item difficulty, a comparative leaderboard,
human-calibrated semantics, cross-model reproducibility or production maturity.

## Human-interface boundary

The new reference v2 interface enforces ordered blind-first stages, locked numeric
ratings, separate text-supported practice, keyboard interaction and isolated
in-memory sessions. Browser checks are engineering evidence. The original governed
interface and protocol remain intact. This reference neither collects participant
data nor qualifies consent, identity, storage, withdrawal, screen-reader usability
or co-design with people with disabilities.

## Acceptance and threats

Focused negative tests reproduce the diagnosed failures. The complete harness,
independent agent code review and hosted checks are required before integration.
Agent review supplies engineering challenge only; it is not independent human
rights review, expert ontology validation, participant evidence or independent
scientific reproduction. New licensed historical SVGs remain candidate admissions
outside the accepted rights inventory. The methods draft explicitly labels
calibration and external preregistration as outstanding.
