# T25 empirical and operations acceptance package

Prepared 20 December 2026. This package is engineering preparation at E2.
T25 remains P3 partial. The source permission is already accepted; scientific
and operational acceptance remains open.

## Source and ownership reconciliation

The implementation starts from remote main
`06713ef8a630492d5d27075365a7b7fec863acd3`.
[PR #245](https://github.com/edithatogo/pelican-bench/pull/245) received the bounded
source admission. [T25 #231](https://github.com/edithatogo/pelican-bench/issues/231)
and [P3 #230](https://github.com/edithatogo/pelican-bench/issues/230) remain open;
P0–P2 remain complete as inherited engineering evidence. Remote T25 searches found
no open track PR or documented competing owner at reconciliation time.
The maintenance receiving work associated with PR #266 remains outside this track.

The [approved manifest](../../../data/candidates/licensed-history/manifest.json)
has exact digest
`sha256:eb3d19c127387f2b022d94d58d5e8174f766e72b68437e649b7c21c4053790f9`.
The [steward decision](../../../benchmark/evidence/requested-track-followup-2026-12-15/t05-source-steward-decision.json)
permits those six SVGs and their MIT notice only. README remains linked metadata.
No inventory, source revision, permission, prior receipt or inherited requirement
changes in this work.

## Artifact reconciliation

Full source hashes, revision/path bindings, render identities, explicit missing
fields and exclusions are emitted in the fresh analyzer report's `acceptance`
section. Its inventory and rights-ledger hashes bind every row to the approved
scope. Publication timestamps remain Git committer metadata. They do not provide
a generation time or a justified generation-time uncertainty interval.

| Approved artifact | Approved upstream revision | Retained static outcome |
| --- | --- | --- |
| Qwen3.6-27B-PRISM-PRO-DQ-agent.svg | 8dec7ffc5bac8eda112d7ed5bdde6177dbf329d6 | Accepted |
| Qwen3.6-27B-PRISM-PRO-DQ-code.svg | 8dec7ffc5bac8eda112d7ed5bdde6177dbf329d6 | Accepted |
| Qwen3.6-27B-Q4KM.svg | 8dec7ffc5bac8eda112d7ed5bdde6177dbf329d6 | Accepted |
| Qwen3.6-35B-A3B-UD-IQ4_XS.svg | 8dec7ffc5bac8eda112d7ed5bdde6177dbf329d6 | Accepted |
| Qwen3.8-27B-UD-Q4_K_XL.svg | b14acbb2ebe9d9be5f0dec3d35d8f4ae6fcaa432 | Animated rejection; no static render |
| Qwen4-35B-A3B-NVFP4-KVFP8.svg | f57fa0b6587d4d7a4dbea95a06d850fb07200c61 | Accepted |

These are the outcomes in the
[authorized 15 December replay](../../../benchmark/evidence/requested-track-followup-2026-12-15/t05-authorized-history-analysis.json).
Static inspection acceptance and canonical render availability are separate.
The regression includes accepted inspection with missing/failed rendering.

For all six artifacts, the admitted inventory and retained evidence supply no
authenticated generation timestamp, original execution receipt, immutable model
revision, original prompt/configuration, or calibrated semantic assessment.
Publisher labels remain attributed labels. Filename words such as "agent" or
"code" do not authenticate an execution stratum.

The aggregate therefore has six retained artifacts, zero eligible temporal
observations, and null temporal estimate and interval. Null means the quantity
is unidentifiable or unmeasured. It is not a measured zero effect, a zero-width
interval, or evidence of no improvement. The rejected animation stays in the
inventory and exclusion denominator.

## Evidence intake and empirical analysis

This package does not create another intake service. Future authorized evidence
must use the existing contracts and undergo substantive review:

1. **Original generation and execution.** The source publisher/custodian must
   supply contemporaneous records tied to each approved artifact hash: original
   raw response, task/prompt, model and immutable revision, generation settings,
   attempt identity and generation-time basis. Use the existing
   [TrialRecord and RunManifest](../../../src/pelicanbench/models.py) and
   [provenance export](../../../src/pelicanbench/provenance.py) to represent verified
   evidence. A newly authored manifest cannot authenticate a historical run.
   Any different artifact or source revision needs a new bounded rights decision.
2. **Semantic annotation.** Reuse the
   [human evaluation protocol](../../../docs/human-evaluation-protocol.md):
   blind recognition, locked response, prompt-aware assessment and same-task
   pairwise comparison. Original prompts are unknown for this inventory, so
   prompt-aware comparability remains blocked. Bind actual observations to the
   canonical render hash with `SemanticAssessment` and `QuestionAssessment`.
   T07 supplies calibrated measurement; T26/T27 retain production collection.
   Keep rater identities and blinding maps in their approved private stores.
3. **Calibration.** Reuse
   [verify_calibration_receipt](../../../src/pelicanbench/semantic.py), including
   bound protocol, rubric, observations, judge revisions and an independently
   approved human decision digest. Integrity verification does not establish
   study validity. Source labels, fixture assessors and model self-judgement
   cannot substitute for actual calibrated measurements.
4. **Temporal estimability.** Before any empirical temporal fit, the T25
   scientific owner and T09 statistical owner must lock the estimand, time basis,
   independent sampling unit, comparison strata, measurement revision, uncertainty
   method and exclusions. Check task/prompt, interface, model, settings, renderer,
   scorer and rater confounding. Four artifacts share one publication timestamp;
   the six convenience-source artifacts provide no authenticated repeated
   same-condition temporal comparison.
5. **Uncertainty and exclusions.** Preserve all attempted/admitted artifact
   identities and explicit reasons for missing provenance, unavailable/failed
   render, uncalibrated annotations or an inestimable comparison. Propagate
   justified time uncertainty and calibrated measurement uncertainty only after
   their evidence exists. Do not impute generation times from file/commit dates,
   infer model identity, discard the animated rejection, or select an estimator
   after seeing a favourable trend. Record a null estimate if a required gate
   fails.

The existing [longitudinal summary](../../../src/pelicanbench/longitudinal.py)
remains a descriptive slope per available observation, with equal-time input
ordering preserved. It is not an elapsed-day slope, a causal progress estimate
or an estimate of model reliability. No new temporal estimator is justified by
the currently admitted evidence.

## Independent operations procedure

The benchmark steward must name a source custodian, an independent operator and
a witness before accepting an operations receipt. These roles are not assigned
or performed by this document. Agent code review supplies engineering review
only.

The operator should use the existing approved local environment or an ordinary
free public runner for the already public, admitted inputs. Record the exact
implementation commit, runtime, lock hash, command, exit code, output path/hash,
operator/witness and deviations. Use a fresh checkout with the pinned Conductor
submodule and a fresh output path:

```bash
uv sync --locked --extra dev --python 3.14
uv run --locked --extra dev python scripts/check_rights.py
uv run --locked --extra dev python scripts/analyse_licensed_history.py \
  --output artifacts/t25-history-independent.json
uv run --locked --extra dev python -m pytest -q \
  tests/integration/test_licensed_history.py \
  tests/edge/test_longitudinal_integrity.py \
  tests/contract/test_longitudinal_scaling.py \
  tests/contract/test_candidate_permission_scope.py
uv run --locked --extra dev bash scripts/harness.sh
```

Compare inventory/ledger hashes, all six artifact identities, observations,
descriptive timeline and outcome counts with the retained receipt. Compare each
available render hash and record platform differences explicitly. The full report
hash includes runtime evidence and may differ between environments; do not replace
it or ignore a scientific-field difference to obtain a match.

A successful engineering replay does not close empirical operations until the
authentic generation, measurement and temporal prerequisites are also reviewed.
The independent receipt must state which scope actually ran and distinguish the
operator from the implementer.

Reuse the existing
[source incident and archival procedure](../../../docs/longitudinal-image-analysis.md#change-and-incident-handling).
A fixity, permission or provenance dispute stops promotion. Preserve original
records, failed attempts, the applicable accepted decision and a dated superseding
disposition. The steward owns permission decisions; the designated custodian
must record backup location, access, retention and a witnessed recovery receipt
using existing repository recovery tools. Do not duplicate T22 recovery tooling
or represent a prepared checklist as a recovery or incident exercise.

## Remaining acceptance and responsible action

| Gate | Evidence needed | Responsible next action |
| --- | --- | --- |
| Original generation/execution | Artifact-bound authentic records and justified time basis | Source publisher/custodian supplies; benchmark steward reviews authenticity and scope |
| Calibrated semantic measurements | Actual render-bound ratings, applicable locked protocol, uncertainty and approved calibration receipt | T07 calibration owner; T26/T27 collection owners |
| Empirical temporal validity | Prespecified estimable comparison and independent uncertainty/exclusion review | T25 scientific owner with T09 statistical owner |
| Independent empirical operations | Named operator/witness, real execution, custodial backup/recovery and incident acceptance receipts | Benchmark steward designates roles; independent operator executes |
| Stable-release checkpoint | Complete harness, actual protected receiving checks, all scientific/operational exit evidence | Implementer and designated integrator; steward retains scientific promotion authority |

## Compatibility and deliberate limitations

This is an additive report section on the existing analyzer. No normative score,
historical observation, descriptive formula, source scope, model execution,
dependency, workflow or release criterion changes. The new regression compares
the actual admitted replay's observations and timeline with the retained
15 December report. The current analyzer explicitly reports missing evidence;
it does not ingest or certify new empirical receipts.

The [plan](plan.md) retains the original unfinished tasks. Track metadata and
shared generated registries remain unchanged because P3 is partial and E2 is
unchanged. Subsequent evidence must be dated and separately bound; it cannot
retroactively relabel this preparation as empirical or independent acceptance.

## Publisher setup declarations — 21 December 2026

Read-only inspection of the upstream README **at each already-approved SVG revision** found a publisher-declared shared prompt, `Generate an SVG of a pelican riding a bicycle.`, and claims of `llama.cpp` local execution. Exactly five corresponding launcher config files exist at the respective approved revisions. Their Git blob identities are recorded in [the attribution receipt](evidence/publisher-declarations-2026-12-21.json); **the configs are links, not newly admitted source artifacts**.

| Admitted SVG | Approved upstream revision | Publisher config evidence |
| --- | --- | --- |
| `Qwen3.6-27B-PRISM-PRO-DQ-agent.svg` | `8dec7ffc` | `4fe109b3` publisher config blob |
| `Qwen3.6-27B-PRISM-PRO-DQ-code.svg` | `8dec7ffc` | `acceefc0` publisher config blob |
| `Qwen3.6-27B-Q4KM.svg` | `8dec7ffc` | `681821de` publisher config blob |
| `Qwen3.6-35B-A3B-UD-IQ4_XS.svg` | `8dec7ffc` | `e0b887ce` publisher config blob |
| `Qwen3.8-27B-UD-Q4_K_XL.svg` | `b14acbb2` | `bee071c6` publisher config blob |
| `Qwen4-35B-A3B-NVFP4-KVFP8.svg` | `f57fa0b6` | No matching config in approved revision |

These are useful *publisher-attributed* descriptions only. No independently authenticated per-attempt raw request/response, contemporaneous log, weight revision, generation timestamp or proof that a particular config generated a particular admitted SVG was supplied. The README's descriptions are not blinded calibrated annotations. An original prompt is therefore still **unverified at the execution boundary**, although a prompt is publicly claimed; the prior evidence-intake requirement remains unchanged. No timestamp or prompt metadata is promoted to temporal or semantic acceptance. The sixth SVG has no config file in its approved revision. Rights scope, source count, exclusions, zero temporal-eligible observations and null temporal estimates remain unchanged.
