# T14 admitted-fixture qualification and accountable-gate handoff

## Source and scope

This contribution starts from received main
`06713ef8a630492d5d27075365a7b7fec863acd3`, tree
`46019e352912c7f9183b730434bb7bf3c4950aa1`, in an isolated worktree.
The remote ownership check found no open T14 PR or T14 branch. Received PRs
[#175](https://github.com/edithatogo/pelican-bench/pull/175),
[#176](https://github.com/edithatogo/pelican-bench/pull/176),
[#177](https://github.com/edithatogo/pelican-bench/pull/177) and the later
[#248](https://github.com/edithatogo/pelican-bench/pull/248) already supply the
frozen preparation, synthetic contracts and inactive workflow packages.
Shared maintenance from PR #266 remains outside this T14 contribution.

P2 and P3 remain partial, evidence remains E2, and score compatibility remains
`none-until-normative-release`. Issues #95, #96 and #97 remain open. The benchmark
steward decides scientific authority and is not a required rater.

## Root cause and compatibility

The declared-artifact scorer read `inspect_svg(...).features` without checking
whether inspection succeeded. Ordinary malformed XML became an empty role set.
A malformed before input could receive full repair credit; a malformed after
input could become a numeric loss score. Both inputs share `_declared_roles`.

The fix uses the existing `assert_safe_svg` helper at that shared boundary.
Invalid inputs raise the existing `SVGSecurityError`. Valid inspections and all
valid-input arithmetic are unchanged. No parser, dependency, interface or new
scoring method is introduced. `render-repair-v1`, its thresholds and renderer
bytes remain unchanged. D044 is neither amended nor reissued.

The eleven cases in `tests/test_t14_repair_contract.py` cover both public repair
pairs, malformed input on each side of both scorers, newly satisfied targets,
preservation losses, duplicate loss reporting, exact synthetic foreground
accounting, dispersed edits, source-label independence and canvas bounds.
Repeated native rendering checks deterministic replay on this environment.

The current metrics have deliberate limits:

- Declared-role presence does not establish geometric or semantic repair.
- Added-ink components can represent a beneficial correction or a new defect.
- `renders_match` means equal foreground masks. The test records that a color
  change can change the full render hash while leaving this field true.
- Locality and retained foreground need governed human calibration before they
  support visual-quality claims. Changing these field meanings requires the
  separately versioned bridge process in [the lifecycle policy](../../../docs/t14-lifecycle.md).

## Verification record

The local environment used Python 3.14.11, uv 0.13.15, Cairo 1.18.4,
CairoSVG 2.9.1 and Pillow 13.0.0, with the existing locked development extra and
Conductor submodule `6e8f9a860bcdd6a2c423473c12e745200688c633`.

| Check | Observed result |
| --- | --- |
| Existing longitudinal/repair tests on unchanged base | 5 passed |
| New malformed-pair regression on unchanged base | 2 failed: expected exception was not raised |
| Focused existing and new repair tests after the fix | 16 passed |
| D044 pending-freeze validator on base and after the fix | Both passed; ratings and downstream gates remain unauthorized |
| Separate agent review of applied source and tests | No substantive findings; engineering review only |
| Ruff check and formatter check | Both passed for the source and new tests |
| Generated issue manifest and Conductor views | Passed: 28 tracks, 112 phases, five retained release blockers; views current |
| Local full harness at commit `30395aa` | Entered the test phase, then executor transport recovery timed out; no completed result |
| Candidate hosted gate | Use the source-bound run receipts in [PR #270](https://github.com/edithatogo/pelican-bench/pull/270); verify the final candidate head before integration |

Local storage/runtime interruptions occurred before implementation and during the
first patch attempt. The failed patch had not changed the scorer. After recovery,
the worktree was inspected, the patch applied once, and the locked environment
restored. The later full-harness attempt also lost executor transport. The GitHub
connector carried the reviewed five-file change to initial candidate
`e338d89ddf8a8565da1151ab80df399938ec04ea`, tree
`8518658e12d4e7d56453eae14c74d47f8a87161a`; remote file readback and a separate
agent review verified the submitted source and scope. Interrupted work is not
counted as a successful test. The Entire CLI
was unavailable; no development-session checkpoint is claimed.

The existing base CI
[run 50614561613](https://github.com/edithatogo/pelican-bench/actions/runs/50614561613)
passed. This is received-base evidence only. The new PR requires its own checks,
including the unchanged 90% combined coverage gate. Native Linux evidence does
not establish new macOS, Windows or independent recovery qualification.

## Prepared packages and outstanding authority

The following existing packages are the handoff. They remain inactive and contain
no newly invented identity, rating, consent, witness or external-review result.
The historical sole-steward route does not make the owner a required rater or
transfer that route's authority to participants.

| Gate and existing package | Evidence needed and responsible next action |
| --- | --- |
| Blinded empirical rating: [rating/custody template](../../../docs/t14-rating-custody-template.md), [custodian handoff](../../../docs/t14-custodian-handoff.md), [post-freeze runbook](../../../docs/t14-post-freeze-runbooks.md) | Steward decides the separately versioned participant route, prospective assets/protocol, operator, private storage and collection scope. The accountable operator and custodian document consent, withdrawal, accessibility and separation before assigning governed human raters. Promotion-grade inter-rater claims require the existing multi-rater/adjudication prerequisites. Historical sole-steward authority is insufficient. |
| Calibration: [frozen analysis plan](../../../benchmark/evidence/advisory/t14/prospective-statistical-analysis-plan.json), [statistics validator](../../../scripts/validate_t14_prospective_statistics.py), [analysis implementation](../../../scripts/analyze_t14_prospective_statistics.py) | Obtain eligible blinded human responses and an explicit analysis decision. The analyst validates authorization, completeness, missingness and the original ledger before only the permitted prespecified calculations. Restricted joins need a separate custody-mediated authorization. Agents cannot replace missing ratings. |
| External scorer review: [challenge template](../../../docs/t14-external-scorer-challenge-template.md) | Steward commissions an external challenger distinct from preparation agents. Bind the exact reviewed source and task/scorer/renderer/judge commitments; obtain the independence declaration, immutable command/results/failures and dispositions. This PR's agent review does not meet that gate. |
| Independent recovery: [witnessed-recovery template](../../../docs/t14-witnessed-recovery-rehearsal-template.md), [P3 intake](../../../docs/t14-p3-gate-intake.md) | An independently identified operator/environment restores an exact tag/archive, runs the full harness and lifecycle/NLP replay, compares output hashes and retains failures. A real witness supplies the signed or hash-bound acknowledgement. This worktree is E2 engineering evidence only. |
| Scientific promotion and release | Steward separately decides any restricted join/unblinding, normative score promotion, attestation, release and publication after the required evidence exists. Repository integration and green CI exercise none of those authorities. |

## Integration handoff

The implementation agent prepares one focused PR. The designated integrator owns
protected integration, receiving-main checks, branch pruning and archival.
[PR #270](https://github.com/edithatogo/pelican-bench/pull/270) retains the live
candidate execution record. The engineering tasks stay in progress until the
required candidate gates are observed; the wider scientific gates remain open.
No shared registry, workflow, decision log, learning ledger or other track is
edited here. Track phase/status metadata stays unchanged. Final readiness must
be assessed against the actual candidate checks and review, without closing the
human, external scorer or independent recovery gates above.
