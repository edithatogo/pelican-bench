# V1 protocol amendment 005: review remediation

Recorded 15 December 2026 (Australia/Brisbane), against main
`2e215c6f1e9446d9033dc9911d7cc4d49a79a3a8`.

## Reason and scope

The repository review reproduced six defects in the execution and evidence controls:
power recommendations independent of the stated design; reassessment accepting empty
or summary-only observations; calibration labels promoting fixture evidence; judge
calls preceding the input firewall; resumable canaries without complete identity
binding; and protocol verification accepting incomplete locks. These defects could
make engineering fixtures appear to support scientific decisions.

The owner authorized implementation following the review. This amendment records
the resulting protocol revision `PB-PROTOCOL-2026.08-r5`. It does not certify an
empirical release, approve human ratings, unblind a study, or authorize publication.
No comparative model results or hidden challenge outcomes were used to tune these
changes. The candidate task identity commitment remains unchanged.

## Changes to interpretation and execution

Power simulation now requires explicit binary-outcome assumptions and reports Monte
Carlo uncertainty, null rejection and retained failures. It uses a bounded two-group
task-cluster sensitivity model. This is E2 design evidence; qualification of the final
cross-classified estimator remains open. The old three-field specification produces
a non-eligible missing-assumptions report, with no recommendation.

Blinded reassessment requires every original replicate for every opaque cluster in
the prespecified core-cohort roster. It calculates pooled binary variance and a
one-way ANOVA intraclass correlation, using a deterministic whole-cluster bootstrap
for conservative nuisance bounds. It applies the existing smallest-option/worst-case
MDE rule to the permitted three, five or seven replicates. The result binds the input
and policy hashes to an additive-wave plan. It cannot execute or approve a wave.
Its task-condition clustering approximation and roster provenance still require
independent validation before an empirical decision.

Semantic scoring requires a verified, approved calibration receipt before admitting
E3 evidence. The receipt binds the benchmark, scorer, exact judge revisions, protocol,
rubric, observations and human approval. The expected receipt digest must come from
the independent approval record. A calibration-version label alone conveys no
authority. Quarantined SVG input is retained but never sent to a semantic judge.

Operational canary qualification now uses the normal adapter and runner and retains
actual attempts, failures and artifacts. Resume requires the same full plan, task
content, immutable model revision, adapter settings, benchmark commit, environment
and firewall policy. Partial attempts require explicit recovery. Synthetic helpers
remain E2 fixtures; successful operational canaries remain technical evidence and
do not automatically admit a production campaign.

Protocol verification now checks the complete independent specification, metadata,
amendment ledger, file hashes and byte lengths, including path containment. The run
identity also binds the environment digest; the result-content digest remains
independent of that environment identity.

## Historical evidence and current qualification

The prior r4 protocol lock is preserved at
`benchmark/protocol/archive/v1-study-lock-r4.json`. The old power, reassessment and
judge fixture snapshots remain historical artifacts, and are removed from active
claims where their semantics are no longer valid. They are not silently regenerated
to disguise the correction.

T14 retains its original frozen renderer-lock bytes, recovered from commit
`670c4043d0fc674ec0d2c895b6fe1544d10a822f`; they match the existing frozen packet's
recorded SHA-256. The differing file from the reviewed main is separately archived.
Current dependency changes are qualified through
`benchmark/toolchains/renderer-current.json`, using two public fixture pixel hashes
measured at the reviewed main and an Inkscape bridge. This limited E2 conformance
receipt cannot replace the frozen T14 record or its custody and human-evidence gates.

## Acceptance

Regression tests must reject the reproduced failures; deterministic replay,
complete-protocol verification, installed-wheel execution, the existing harness and
the current locked environment must pass. The new lock is generated only after
these intended source changes. Later changes to locked scientific code require a
new recorded amendment. The campaign, human-calibration, independent reproduction,
offline security service and publication blockers remain explicit.
