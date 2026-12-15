# T05 exact source admission and descriptive analysis

The benchmark steward accepted the independently reviewed copying and public
redistribution of **six exact SVGs plus their MIT notice** from
`bbinwang/pelican-bicycle` on 15 December 2026. The permitted purpose is attributed
descriptive analysis. The README remains linked metadata. This decision adds a
bounded source permission; empirical temporal validation remains outstanding.

## Decision and evidence

The steward answered **“Accept this exact six-artifact source decision
(recommended)”** to the question identifying public redistribution, the six pinned
artifacts, retention of the MIT notice, the linked-only README, the animated
rejection and the remaining scientific requirements. The
[steward receipt](../benchmark/evidence/requested-track-followup-2026-12-15/t05-source-steward-decision.json)
records that question and response, the observation-time basis, the exact artifact
identities and the earlier and resulting metadata hashes. Its recorded time is an
observation after the response, not a reconstructed message timestamp.

The accepted input is the unchanged
[review packet](../benchmark/evidence/requested-track-followup-2026-12-15/t05-rights-review-packet.json),
SHA-256 `c06ecc22e4fe37884a82482f2592d3a9f546f6e03aece2785a730047fb696840`.
Separate [panel A](../benchmark/evidence/requested-track-followup-2026-12-15/t05-rights-panel-review-a.json)
and [panel B](../benchmark/evidence/requested-track-followup-2026-12-15/t05-rights-panel-review-b.json)
read the original upstream licence, README and immutable repository trees before
the steward decided. Those recommendation receipts and the prepared decision
document remain unchanged as records of the pre-acceptance review. The new steward
receipt records the subsequent acceptance, rather than altering their historical
`accepted: false` fields.

The publisher's pinned [MIT licence](https://github.com/bbinwang/pelican-bicycle/blob/f57fa0b6587d4d7a4dbea95a06d850fb07200c61/LICENSE)
and [README licence statement](https://github.com/bbinwang/pelican-bicycle/blob/f57fa0b6587d4d7a4dbea95a06d850fb07200c61/README.md#license)
are the permission basis reviewed by both panels. Copyright attribution remains
2026 bbinwang. The original licence bytes accompany all six SVGs in the bundle.
The repository's human steward made the source decision; the agent panels do not
represent independent human empirical review or a legal adjudication.

## Retained inventory and actual verification

After approval, seven files were acquired through the GitHub connector at their
reviewed immutable revisions. Each file passed **SHA-256, Git blob SHA-1 and exact
byte-length verification** before retention. No README body was retained. The
[inventory](../data/candidates/licensed-history/manifest.json) contains the full
immutable locators and all fixity values.

| Artifact | Publication revision | Actual length | Fresh static diagnostic |
| --- | --- | ---: | --- |
| `Qwen3.6-27B-PRISM-PRO-DQ-agent.svg` | `8dec7ffc5bac8eda112d7ed5bdde6177dbf329d6` | 2,926 | Accepted |
| `Qwen3.6-27B-PRISM-PRO-DQ-code.svg` | `8dec7ffc5bac8eda112d7ed5bdde6177dbf329d6` | 3,120 | Accepted |
| `Qwen3.6-27B-Q4KM.svg` | `8dec7ffc5bac8eda112d7ed5bdde6177dbf329d6` | 7,868 | Accepted |
| `Qwen3.6-35B-A3B-UD-IQ4_XS.svg` | `8dec7ffc5bac8eda112d7ed5bdde6177dbf329d6` | 7,297 | Accepted |
| `Qwen3.8-27B-UD-Q4_K_XL.svg` | `b14acbb2ebe9d9be5f0dec3d35d8f4ae6fcaa432` | 16,465 | Rejected: animated input is outside the static evaluator |
| `Qwen4-35B-A3B-NVFP4-KVFP8.svg` | `f57fa0b6587d4d7a4dbea95a06d850fb07200c61` | 8,183 | Accepted |
| `LICENSE` | `f57fa0b6587d4d7a4dbea95a06d850fb07200c61` | 1,065 | Copyright and permission notice; not an evaluation sample |

The [new analysis](../benchmark/evidence/requested-track-followup-2026-12-15/t05-authorized-history-analysis.json)
retains all six observations: five static accepts and one animated rejection. The
animated input is not rendered or removed from the denominator. This report is
new execution evidence under the accepted permission scope. The
[earlier diagnostic](../benchmark/evidence/source-history-2026-12-15/candidate-history-analysis.json)
remains unchanged and describes its own earlier acquisition state.

To reproduce the new analysis, choose a fresh output path:

```sh
python scripts/analyse_licensed_history.py \
  --output artifacts/licensed-history-new.json
```

The analyzer refuses to overwrite historical reports. It audits the source
decision, verifies the retained licence and each declared byte artifact, and
requires the bundle to contain exactly the retained files plus its manifest.
Permission for these bytes does not make the candidate empirically admitted:
`admission_status` remains `pending-independent-review`, `release_eligible` is
false and `empirical_release_claim_permitted` is false. The report remains E2.

## Artifact scope enforced by the rights audit

The new ledger entry explicitly declares `scope: exact-candidate-inventory` and
requires `candidate_inventory.manifest_path` plus
`candidate_inventory.manifest_sha256`. This binds the source ID, repository-relative
bundle path and **exact manifest bytes**, including line endings. The registry's
`content_hash` refers to the same manifest.

Previously, a redistribution entry authorized candidate files whose hashes matched
an editable manifest. Updating both a file and its manifest could therefore
silently expand an exact-artifact approval. The scoped decision now causes both
the generic rights audit and the historical analyzer to fail when that approved
inventory changes, when its hash is omitted, when its source identity is relabelled,
or when its bundle is moved. Each required scope field must be present and valid;
two sources cannot claim the same scoped manifest path. Scoped candidate permission
also cannot authorize non-bibliographic content in unrelated sourced JSONL files.

Existing unscoped ledger entries preserve their established contracts. In ledger
schema 1.0.0, `decision_receipt` is reserved for this bounded candidate contract and
must reference a confined repository-relative JSON path. A receipt-bearing entry
must retain both scope fields: deleting their pair cannot downgrade the new
decision to legacy source-wide permission. An entirely different permission record
requires a new steward decision and review. The audit verifies the recorded
contract and byte identity, not the authority of someone editing the ledger.

The implementation was tested first with disposable project-original fixtures:
23 tests failed before the guard existed. The shared audit fix passed those cases
and the established source-rights tests. Independent implementation review then
reproduced the scope-pair downgrade while the new receipt marker remained. Five
additional failing tests captured that case and invalid receipt paths/types. The
receipt-marker fix passed all 142 targeted scope, analysis, rights and
bibliographic-boundary tests. The actual rights checker passed for five registered
sources and 255 sourced records. The
[verification receipt](../benchmark/evidence/requested-track-followup-2026-12-15/t05-admission-verification.json)
binds the exact commands, code, metadata and analysis used for those results.

## Preserve the original T01 acceptance

The original [T01 packet](rights-review-packet-t01-2026-08-19.md) remains unchanged.
It accepted four registered sources, six ledger decisions and five exact input
files at its recorded historical scope. Before this incremental change, all five
accepted hashes still matched the main-branch checkpoint
`45fc51bb759ecf2890752fc13de6a6e7db8008a9`.

This decision appends one source and one artifact-scoped ledger decision. All four
existing source entries and all six existing ledger entries are preserved. The
three fixture/derived files from the T01 acceptance remain byte-identical. The
registry and ledger necessarily have new whole-file hashes; the old receipt is
not relabelled as approval of those new bytes.

| Changed metadata | Before admission SHA-256 | Accepted resulting SHA-256 |
| --- | --- | --- |
| Source registry | `2270abde106c3a5962f04947eb38f1d67472354456fb5e3a41d93ffd0024f793` | `cd64b01d908021cead56425339603320777f0113077a0e7d9e04f666bf670067` |
| Rights ledger | `db3e940c1939947315baabb406804fc1cb915ba14f270254ab3466127d1bf73f` | `b18303304ff8711204725845c5ccc66087e2d0a838a451337728b8d1524d49ee` |
| Candidate manifest | `6a1561675f0165739cb5ca2b9dcfd30cf15a478f30b324361f12655cea622b05` | `eb3d19c127387f2b022d94d58d5e8174f766e72b68437e649b7c21c4053790f9` |

The current permission is incremental and prospective. It does not retroactively
authorize the earlier removed acquisition or change the historical packet's
statements about its own inventory. Existing source restrictions, including Simon
Willison's commentary and linked images, continue to apply.

## Remaining scientific acceptance

Git commit dates establish publication dates only. Model names are the publisher's
attribution; no authenticated model execution, immutable weight revision or
original run receipt has been supplied. Six convenience-source artifacts across
different models and settings do not establish representative temporal progress or
causal reliability. Static parsing and rendering do not supply calibrated anatomy,
mechanics or interaction scores.

Empirical temporal validation, reviewer calibration, stable-release acceptance
and the remaining scientific release criteria therefore remain open. Neither this
source admission nor its fresh descriptive report changes release-blocker status
or evidence levels.
