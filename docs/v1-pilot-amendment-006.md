# V1 protocol amendment 006: judge sensitivity and evidence admission

Recorded 15 December 2026 (Australia/Brisbane), against main
`d94e5300531f83f9999e21038cd1a7ca640a9873`.

## Reason and scope

The remaining-work review found that the legacy judge-qualification helper could
label supplied human-agreement numbers as empirical evidence without the verified
calibration receipt required by the panel API. This amendment closes that path and
adds the requested judge sensitivity diagnostics. It records prospective revision
`PB-PROTOCOL-2026.08-r6`; the previous r5 lock is preserved unchanged in
`benchmark/protocol/archive/v1-study-lock-r5.json`.

The candidate task commitment, normative scoring, judge panel and prespecified
canary ordering remain unchanged. No live provider calls, human observations or
hidden challenge results were used to develop these changes. No existing fixture
is promoted to empirical evidence.

## Qualification boundary

The legacy helper is now explicitly an E2 diagnostic. Raw agreement numbers can
describe compatibility but cannot establish empirical qualification. Only the
existing verified panel path may admit E3 evidence, and it still requires exact
judge, benchmark, scorer, rubric, protocol and observation bindings with independent
approval of the receipt digest. A successful endpoint canary remains technical
execution evidence rather than human calibration.

## Sensitivity analysis

`analyse-judge-sensitivity` accepts explicit quality observations with judge ID and
revision, role, dimension, task, artifact and score. Agreement observations cannot
stand in for quality scores. The analysis requires matched panel coverage and uses
equal family weighting, prespecified within-task canary ordering, leave-one-family-out
ranking diagnostics and whole-task bootstrap intervals for matched generator-family
contrasts. Missing generator-family metadata remains unavailable rather than being
inferred. Input and bootstrap work are bounded.

These descriptive diagnostics are E2 and remain separate from normative scoring.
They do not implement the final crossed judge/rater/task hierarchical model, correct
for a selected convenience sample or establish causal family bias. Prospective
sampling, human calibration, final-estimator qualification and independent
reproduction remain open.

## Acceptance

Regression tests must reject raw-agreement promotion, invalid or incomplete panels,
identity mismatches and unbounded requests, and preserve task-cluster uncertainty.
The current lock now includes `qualification.py` as well as the changed sensitivity
and CLI sources. The complete harness, protocol verification and protected native
checks must pass before integration. Historical T14 evidence and all empirical,
offline-security and publication gates remain in force.
