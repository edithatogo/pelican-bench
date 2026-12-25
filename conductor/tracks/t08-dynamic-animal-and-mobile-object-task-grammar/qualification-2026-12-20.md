# T08 candidate qualification — 20 December 2026

## Source, scope and claim

Base: [06713ef8a630492d5d27075365a7b7fec863acd3](https://github.com/edithatogo/pelican-bench/commit/06713ef8a630492d5d27075365a7b7fec863acd3).
Work began in a fresh isolated worktree using the repository's Conductor implementation
and review skills. Issues [#56](https://github.com/edithatogo/pelican-bench/issues/56)
and [#57](https://github.com/edithatogo/pelican-bench/issues/57) remain open.
The received baseline remains **E2, P2 partial, P3 planned**.

The focused validator change reuses the existing prospective snapshot's complete
task-set hash and binds its identity commitment to the actual candidate. All serialized
task fields and their frozen order are checked. Existing identity, coverage and exact
canary-subset checks remain intact. Missing, unreadable, malformed or non-object
prospective snapshots return an error finding.

This establishes canonical task-content fidelity against a trusted versioned snapshot.
It does not establish byte-identical formatting, semantic regeneration, empirical
difficulty, model admission or independent-environment reproduction. No generator,
dependency, runner, protocol, frozen input or score is changed. New candidates need
their own reviewed freeze.

## Frozen candidate and prospective preparation

| Panel | Prompts | Scenarios | Models | Replicates | Planned generations |
| --- | ---: | ---: | ---: | ---: | ---: |
| Heritage | 1 | 1 | 6 | 3 | 18 |
| Exact Castillo bridge | 48 | 48 | 7 | 3 | 1,008 |
| Interface confirmatory | 64 | 32 | 6 | 3 | 1,152 |
| Total | 113 | 81 | 7 unique | 3 | 2,178 |

The nine-task canary is a selected subset, with 63 planned qualification cells across
the seven frozen endpoints. The confirmatory panel crosses four animals, eight objects,
four interface strata and two controlled prompt formulations. The bridge preserves its
original wording and documented plane ambiguity. The separate 33-task alpha remains
an unchanged historical artifact.

Identity commitment:
sha256:757e79a0bcd143214268e43c4f42abb273955d9c164b952dca0d6ca123f0bcb8.

Complete task-content hash:
sha256:b5be11f49921d65db45cff254900d5a3f97686eb9936dd0b080b99bbb5fa2e7e.

Candidate validation passes with 100% exact source-prompt coverage. This is a task-design
property, not a performance estimate. The existing analysis plan and allocation provide
the prospective preparation; no replacement orchestrator is needed.

For item-difficulty analysis, retain heritage, bridge and confirmatory panels separately;
keep failed generations, retries and missing assessments in their specified denominators;
estimate task/scenario, animal, object, interface, prompt and model effects with uncertainty
only after eligible outcomes exist. The three/five/seven replicate reassessment remains
blinded. The task difficulty field is a design label, not calibrated empirical difficulty.
No estimate is imputed from task counts or fixtures.

## Reconstruction limitation

The checked-in rotating grammar declares **0.3.0**. All 64 confirmatory rows declare
**0.4.0**, including canoe and paddles, which the checked-in grammar does not supply.
The candidate's article-bearing templates are not directly supported by the current
task builder. Inspection of current source and relevant Git history did not locate
a committed complete candidate-regeneration recipe.

Existing generator, ontology and visibility controls are tested as they stand. This
work neither invents a replacement recipe nor rewrites the candidate to fit the older
grammar. The T08 owner must recover original generation inputs or review an exact
reconstruction before claiming complete source-to-candidate regeneration.

## Checks and bounded review

The locked local environment used Python 3.14.11 and uv 0.13.15. The pinned Conductor
submodule was initialized at 6e8f9a860bcdd6a2c423473c12e745200688c633.

| Check | Actual result |
| --- | --- |
| Pre-change focused baseline | 38 passed |
| First regression run before implementation | Nine new cases failed as expected; four existing cases passed |
| Post-fix candidate, grammar, visibility, allocation, bridge and CLI tests | 59 passed in 3.49 seconds |
| Separate-agent candidate regression replay | 18 passed in 0.70 seconds |
| Focused Ruff and whitespace checks | Passed |
| Existing study-protocol verifier | 61 files checked; no missing files, mismatches or errors |
| Full local harness | Exit 137 before completion; last inspected test progress 23%; cause not established |
| Hosted checks | Pending PR execution |

The independent agent traced CLI, repository-validation and release-packaging callers.
One finding about missing/malformed snapshot handling was fixed and retested. No
material code finding remains. Reviewed Git blobs:

- Validator: 1b51f671f2da5e8224ced0540717fc993bc40a27.
- Regression tests: 1956b4a0bfea78f453c9b844f815aed6fd944d63.

This is separate-agent code review in the same environment, not human or E4 evidence.
Entire is configured by the repository but its CLI was unavailable. The executor
disconnected during an earlier focused attempt; its unrecovered outcome is not counted.
The later 59-pass rerun is the completed result. The full local harness was killed
with exit 137 during another reconnect; no passing full-harness claim is made.

See [verification-2026-12-20.json](./verification-2026-12-20.json) for source bindings,
commands and observed outcomes. Existing hosted gates must qualify the published source.

## Execution admission and remaining gates

None of the seven frozen endpoints is admitted by the current model-eligibility registry.
The four existing NIM entries belong to the separate 33-task alpha and are not substitutes
for this cohort. All 2,178 planned cells remain qualification-required, and the campaign
has no approved hard budget.

The supplementary fixed Qwen3-4B CPU canary is outside the prospective cohort. Its latest
retained r10 execution,
[run 49479664443](https://github.com/edithatogo/pelican-bench/actions/runs/49479664443),
completed the workflow but **failed model qualification**: nine retained cells, seven
complete SVGs, four secure renders, three source rejections and two incomplete responses.
T10 owns these receipts and earlier negative runs. This change makes no model calls,
adds no credentials or spend, and substitutes no cohort members.

| Unmet gate | Evidence needed and next owner action |
| --- | --- |
| Integration qualification | T08 implementer/integrator: retain complete current-source harness and hosted results, then use the existing protected integration route |
| Complete candidate regeneration | T08 owner: recover original 0.4 inputs or review an exact reconstruction without changing frozen inputs |
| Prospective execution | T10 and repository owner: qualify exact endpoints/revisions, terms, prices and compute, and approve a hard campaign budget before launch |
| Empirical difficulty and prompt sensitivity | T08/T09 with T07: collect eligible outcomes and calibrated semantic assessments; retain failure denominators and report uncertainty |
| Independent reproducibility | T10/T20: retain attributable replay by an independent environment or team |
| P3 hardening | T08/T20: meet the original resource, fuzzing, supply-chain, migration and operational-ownership criteria |

Only T08-owned records are updated. Shared registry/status views, release blockers,
T10 records, protocol locks and historical evidence keep their existing meaning.
PR #268, observed during publication preparation, owns dispatch documentation and
Conductor index navigation; this change does not overlap those files.
Merging, branch pruning and archival remain with the designated integrator.
