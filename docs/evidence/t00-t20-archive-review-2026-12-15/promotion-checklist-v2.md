# T00–T20 archive preview: promotion checklist — version 2, 15 December 2026

**Preparation only. No promotion, approval record, issue creation, issue move, commit or remote write is performed by this document.** Use it only after an actual owner decision has been supplied for the exact reviewed packet. A missing, ambiguous, declined or mismatched decision stops promotion; a command-line flag cannot replace it.

Reviewed against the preview helper `sha256:fefc6739b826c198ac58a6001422a9d2e465aaf8de17d0b4432f639a8779c0e7` and guarded sync implementation `sha256:9fc56e74560588fdd333ab4fe5c5fea99fb5a3ec85d02bd539584ac437c39653`. The frozen 52-case verification qualifies that sync implementation; it does not establish execution of this promotion procedure.

Version 2 corrects the reviewed helper binding and requires the third exact T12 compatibility file, `spec.md`. It leaves the original checklist unchanged at `sha256:75d82d474eff1e0f2dd25d29e5974a8b7a8a64968b7452a7e11d3e99da80b14f`. The scope-decision and guarded issue-reparenting contracts below are unchanged.

## 1. Required immutable inputs

Record actual paths, byte lengths and `sha256:`-prefixed file digests. Hash complete file bytes; do not hash a selected JSON subsection or reserialize a retained file before checking its digest.

| Symbol | Required input | Required agreement |
|---|---|---|
| S / T | Final received source commit and its Git tree | The refreshed proposal and actual preview receipt name exactly S/T. The preview started from a separate clean checkout at S. Earlier ef77 evidence does not cover later changed source. |
| Q / Qh | Complete refreshed proposal JSON and digest | Schema `pelicanbench.requested-track-archive-handoff-proposal.v4`; correct repository; `approved=false`; no stale flag; exact twelve mappings and reconciled packages. |
| R / Rh | Complete actual preview execution receipt and digest | Actual successful execution at S/T, with Qh and the reviewed helper digest. Its historical preview/unapproved/no-remote-write fields remain unchanged. |
| V / Vh | Exact staged preview Git tree plus full generated-file inventory/diff | Covers additions, deletions and modifications, including untracked new track files, generated wrappers, 24 metadata files, registry, package source, derived views and two count-expectation edits. Retain the tree SHA and digest of the inventory/diff. |
| D / Dh | Supplied actual owner-decision JSON and digest | Approves Qh and the same twelve-track mapping, bound to S/T, Rh and V/Vh in the packet presented to the owner. Preserve the actual owner response/reference. |
| I / Ih | Supplied actual GitHub issue-identity readback and digest | Contains all 60 new parent/phase identities and seven unchanged package identities. These come from separately authorized actual creation/readback after approval. |

The reviewed helper validates preservation, stages only the isolated preview index and records its exact Git tree SHA in R. Before the owner question, also retain the full changed-file mode/blob inventory, complete staged diff and independent preservation review. Counts in R alone do not prove that a later working tree is unchanged. Check that the actual index and working files still match V. An ordinary unstaged diff omits staged and untracked new files and is insufficient.

Before promotion, compare the current preview exactly to V and recheck Qh/Rh. Verify every proposal-bound original/dependency file against S and the retained input snapshot. Refuse source, dependency, helper, proposal or preview-output drift. Refresh and re-present changed source instead of silently substituting another revision.

## 2. Owner-decision contract

Consume an actual supplied decision; do not create one from this checklist. The guarded sync reader requires:

| Decision field | Required value |
|---|---|
| `schema_version` | `pelicanbench.acceptance-scope-decision.v1` |
| `approved` | Boolean `true` |
| `proposal_sha256` | Qh |
| `track_map` | Exactly the following mapping, without missing or extra entries |

| Original | Successor | Original | Successor |
|---|---|---|---|
| T06 | T28 | T14 | T34 |
| T07 | T29 | T15 | T35 |
| T08 | T30 | T16 | T36 |
| T09 | T31 | T17 | T37 |
| T10 | T32 | T19 | T38 |
| T12 | T33 | T20 | T39 |

The promotion review must additionally bind S/T, Rh and V/Vh to the actual owner response. Preserve them in D or in the retained record of the exact packet presented with that response. The current sync guard validates registry/proposal/decision hashes and mapping; it does not independently validate extra preview-output fields. Do not describe those additional review checks as automatic sync behavior.

The original request to finish tracks is not a substitute for the explicit decision on carrying unfinished acceptance forward. A response referring unambiguously to the presented packet is sufficient; do not invent an affirmative response or require the owner to retype a digest unnecessarily.

Q remains the immutable request with `approved=false`, even after D approves it. Preserve its snapshots, package records and full digest. Keep original proposal Markdown and R as dated preparation history. Approval is expressed by the separate actual decision and the final registry.

## 3. Preservation checks before and after promotion

- Verify all **49 original track files** at the same-depth successor locations in `proposed_inherited_files`: `inherited-spec.md`, `inherited-plan.md`, `inherited-metadata.json`, `inherited-index.md`, and T12's auxiliary source under its original basename. Keep their bytes identical to Q/S.
- Verify all **44 protected files** for T22–T27 and `conductor/acceptance-transfers.json` against the existing approved anchor. Do not edit that registry or the protected successors.
- Preserve `conductor/release-blockers.json` byte for byte and all **five** derived blocker records, including states, evidence, linked tracks, criteria and existing issue numbers.
- Keep all three exact T12 compatibility copies at their old paths: `spec.md`, `plan.md` and `merge-conflict-detector-adoption-20261202.md`. The adoption note links to the sibling specification and plan; all three copies preserve that navigation at the original directory depth. That folder must still contain **no `metadata.json`**. Only its generated explanatory index may change.
- Preserve every original incomplete plan/auxiliary block and specification obligation. In successor wrappers, edit only the generated prefix before the inherited-content delimiter. Keep embedded inherited sections verbatim; never globally replace strings through historical source text.
- Preserve the exact reconciled partition: **14 completed packages stay on the original engineering tracks; seven unfinished packages retain their existing issues on declared successors**. If the final packet differs, stop and reconcile the packet rather than force these counts.
- Preserve successor `status`, all four `phase_status` values, `evidence_level`, blocker and original evidence entries. Preserve original parent/phase issue identities. The successor slug remains its successor directory basename.
- Keep `conductor/work-packages.json` identical to the verified preview. ID/owner substitutions were already performed and checked in preview preparation; no additional package-field changes belong in promotion.

## 4. Exact local transformation allowlist

Use a separate candidate derived from the verified preview. Preserve the retained preview snapshot and R unchanged.

### The 24 generated metadata files

For each of the twelve archived originals:

- Rename `proposed_acceptance_successor` to `acceptance_successor`, preserving the exact successor ID/path value.
- Set generated `preview_only=false`, `approved=true`, and `scope_decision` to the actual D path/digest reference.
- Replace only the generated preview title suffix and hypothetical blocker wording with the approved bounded engineering description. Keep the four complete engineering phase states already exercised in the preview. Do not relabel the original unfinished acceptance as complete.
- Preserve original track ID, slug, GitHub parent/phase numbers, completed packages, evidence level and original evidence references.

For each of the twelve successors:

- Rename `proposed_engineering_predecessor` to `engineering_predecessor`, preserving the exact archived predecessor ID/path value.
- Set `preview_only=false`, `approved=true`, and the actual `scope_decision` reference. Remove only the generated `[UNAPPROVED PREVIEW]` title suffix, leaving the proposed successor title.
- Preserve inherited acceptance states, blocker, criteria and evidence. Keep `acceptance_transfer_record` exactly `conductor/acceptance-transfers-t00-t20-20261215.json`.
- Populate `github.parent_issue` and all four `github.phase_issues` from I, using actual issue **numbers**. Do not infer, increment or reuse predecessor numbers.
- After final registry serialization, set `acceptance_transfer_binding` to exactly `registry_sha256`, `proposal_sha256` and `decision_sha256`. Their values are the full final registry digest, Qh and Dh respectively. All must be non-null `sha256:` values with exactly 64 lowercase hexadecimal digits.

Remove the proposed relation keys from these generated metadata objects. Do not rename fields inside `inherited-metadata.json`, Q, historical issue records or preserved originals within the new registry.

### Generated prose wrappers

Update only generated archive/successor `spec.md`, `plan.md` and `index.md` wrappers and the generated T12 compatibility index. Replace preview framing with the actual approved engineering/remaining-acceptance description and references to D/the separate registry. Keep every embedded inherited text segment exact. Remove the generated `PREVIEW-ONLY-NOT-APPROVED.md` marker from the applied candidate; its exact historical bytes remain in V.

Approval of this scope split does not establish empirical calibration, participant authorization, an Entire session, publication, a release, independent reproduction or sustained operations.

### The separate transfer registry

Use only `conductor/acceptance-transfers-t00-t20-20261215.json`:

| Field | Approved-registry value |
|---|---|
| `schema_version` | `pelicanbench.acceptance-transfers.v2` |
| `repository` | `edithatogo/pelican-bench` |
| `approved` / `preview_only` | Boolean `true` / boolean `false` |
| `requirements_waived`, `evidence_levels_promoted`, `archive_validator_relaxed` | All remain boolean `false` |
| `source_revision` / `source_tree` | S / T |
| `proposal_path` / `proposal_sha256` | Retained Q path / Qh |
| `approval.decision_path` / `approval.decision_sha256` | Supplied D path / Dh |
| Preview references | Actual R path/Rh and V/Vh, without modifying their historical content |
| Issue-identity references | Actual I path/Ih and successor identities, outside preserved original records |

Preserve every original source/dependency snapshot, issue-manifest record and original/proposed package record. In generated transfer rows, switch only their preview/approval flags and add real decision/identity references. Keep each original proposal snapshot intact, including historical proposed fields. The sync guard compares `original_issue_manifest_record` and `work_packages` to Q exactly.

Capture the actual 60 new parent/phase identities before sealing the final registry/metadata. Their creation and readback are separately authorized after the owner decision. The seven package identities remain unchanged; any later native-parent move results belong in a separate operational receipt.

Omit preview-only operational flags `authoritative_archive_applied` and `issue_mutations_applied` from the sealed approval registry. Record actual local application, remote mutation, merge and receiving facts in separate dated receipts. Do not promise those future results by setting a flag early, or mutate the sealed registry later merely to record receiving progress.

Serialize and hash the registry after all supplied decision/identity references are final, then install that exact digest in all twelve successor metadata files. Do not include a hash of the registry's own complete bytes inside itself. A later registry edit requires rebinding all twelve successors and review; never patch a single digest by hand.

### Derived files and imported records

Import supplied D and I unchanged at their declared repository-relative paths. Regenerate `.github/issues/manifest.json`, `conductor/tracks.md` and `conductor/status.md` from approved metadata, preserving actual issue numbers as below. Do not hand-edit generated bodies. `.github/issue-sync-state.json` may contain only actual supplied/executed remote identities, never anticipated IDs.

No additional implementation change belongs in promotion. Keep the preview's exact 40-track/160-phase/238-item count edits, guarded sync code and strict archive validator. Preserve all other tracked implementation, tests, configuration, original evidence and unrelated files.

## 5. Actual GitHub identity import and seven package moves

I must contain **12 new parent issues plus 48 new phase issues**, each with repository, role, issue number, numeric issue ID, URL and actual readback. Require 60 distinct numbers/IDs, disjoint from existing manifest identities and the seven retained package issues. A dry run, placeholder, guessed sequence or title alone does not establish an identity.

Seed all 60 numbers into the successor records in `.github/issues/manifest.json` **before** regeneration, and persist them in successor `metadata.github`. The generator preserves existing manifest numbers; metadata alone does not seed them. Keep the seven package numbers in the intended successor phase's manifest package records before regeneration.

| Existing package | Successor package | Same issue | Registered old phase issue | Required new phase |
|---|---|---:|---:|---|
| T07-P2-W03 | T29-P2-W03 | 50 | 51 | T29/P2 |
| T07-P2-W04 | T29-P2-W04 | 170 | 51 | T29/P2 |
| T07-P3-W01 | T29-P3-W01 | 171 | 52 | T29/P3 |
| T10-P2-W04 | T32-P2-W04 | 69 | 70 | T32/P2 |
| T17-P2-W03 | T37-P2-W03 | 114 | 115 | T37/P2 |
| T20-P2-W02 | T39-P2-W02 | 131 | 132 | T39/P2 |
| T20-P3-W01 | T39-P3-W01 | 133 | 134 | T39/P3 |

Those old parents were observed during receiving; refresh them at application time. Remote issue creation, updates and native attachment remain a separate authorized operation. This checklist does not invoke `sync_github_issues.py --apply` or any API mutation.

For the separately authorized seven moves, use the guarded path: read actual child/target/old-parent identities, accept already-correct parentage idempotently, or replace only the registered predecessor parent. Retain post-write child and parent readback. Missing, unexpected or unverifiable parentage and failed readback are failures; ordinary optional-API fallback must not swallow them.

If remote work is partial, preserve the partial results and recover the actual existing IDs. Do not fabricate a complete I or declare synchronization complete. On completion, persist the same identities in manifest, successor metadata and observed sync state. Verify every new phase's actual parent is its new track and each retained package has its intended new phase. Original completed-package and original phase/parent identities stay unchanged.

## 6. Final review and receiving gate

1. Recheck Qh, Rh, V/Vh, Dh, Ih and S/T; all 49 original-file digests; the 44 protected digests; all three T12 compatibility copies; and all five blocker records/bytes.
2. Diff against V. Permit only the generated wrapper/24-metadata/registry changes, unchanged supplied D/I imports, deterministic derived views and actual identity persistence listed above. Preserve embedded original text exactly. Confirm no implementation change beyond the already reviewed preview count edits.
3. Verify 40 tracks, 160 phases, 33 work packages, five blockers and 238 total work items. Verify 14 completed original packages, seven carried packages, every existing issue identity and all 60 actual new identities. Verify no duplicate active T12 metadata.
4. Run generator checks and the focused workgraph/acceptance/sync contracts. The strict archive validator must still reject incomplete archived phases/packages. The authority reader must authorize exactly the seven declared moves and grant no replacement authority to ordinary or existing legacy tracks.
5. Follow the repository's full-harness and receiving requirements for the resulting candidate. Record exact source and explicit skips. Earlier S/ef77 logs do not claim execution of changed approved wrappers/count expectations.
6. Record actual approval, local application, publication/merge, receiving and remote issue results separately, with their actual commits, dates and artifact digests. Registry `approved=true` records the supplied scope decision, not those later events.

If a required decision, binding, identity, preservation check or receiving gate is absent or fails, leave the candidate unapplied or explicitly pending. Do not add a bypass, weaken a validator, alter a protected record, promote an evidence level or close an unfinished successor package to force a pass.

## Preparation status

This checklist was reviewed against the frozen helper and guarded sync code above. No actual owner-decision file, identity-allocation receipt or promoted archive was created. No preview, promotion, test campaign or remote operation was executed while preparing it. Candidate repository paths remain untouched.

## Frozen final packet reviewed for this version

These bindings identify the unapproved preview. They do not supply an owner decision or declare any later application, issue creation, reparenting, publication or receiving result. Full-harness and independent-review receipts must qualify this exact tree before the packet is presented as ready; failed attempts remain retained alongside any successful unchanged-input retry.

| Input | Exact binding |
|---|---|
| Source S | `git-sha1:493625694e360ae2dd963ef26dc14962befccbda` |
| Source tree T | `git-sha1:7861836510adc2eb905f74f018408f0b8c955cbd` |
| Complete proposal Qh | `sha256:b9dc8675ca10045109825215db772e4a33a836a94737b200835d557fe98a3904` |
| Proposal companion Markdown | `sha256:62c1119c0f8301c9d34b8166d219df4e119b0b255c260155d4ba067cfa06e1d9` |
| Preview receipt Rh | `sha256:8ccfe23213b29e0383e94f16ccf203715c4a527eee9e1928925efc7bad03bc2f` |
| Staged preview tree V | `git-sha1:7d4bf277d1d114b1d46755d21c388c0d2025ecf0` |
| Complete changed-file inventory | `sha256:12646daa2b37adaf7319ca8fb82638aaca4bc3f34825358502d457019d6c78db` |
| Complete staged diff | `sha256:c95fe44ba36e53e818f0b445910a16e4b04a9e934360e43b46f8ddb770c57549` |
| Independent preservation review | `sha256:1d61cc32eb669ecee7aeb07dffc44ea792a629e61556716cc27945df1af5e11b` |

The preview preserves 49 originals, 78 incomplete plan blocks, 44 protected files and five release blockers. Fourteen completed packages remain on the original tracks; seven unfinished packages retain their existing issues. The 60 proposed parent/phase identities are still null and must be replaced only by actual separately authorized creation/readback.

The exact original-path T12 compatibility files are:

| Original basename | Bytes | Digest |
|---|---:|---|
| `spec.md` | 1,974 | `sha256:945408fc53e41a559861e0f2c84162955658b203a4c13c6403ee44a11f6d7e6e` |
| `plan.md` | 11,602 | `sha256:886e6cb70bdcb2e08c47bbb066fe7e6d9c34036fdf972dc89e9be0283e163315` |
| `merge-conflict-detector-adoption-20261202.md` | 7,995 | `sha256:5472535b3630580537404a708c48b391d060622c82f513e07aa55f040b77eee5` |

All remain under `conductor/tracks/t12-ci-cd-supply-chain-and-entire-provenance/`; its explanatory `index.md` points to the archived predecessor and proposed T33 successor, and no `metadata.json` remains in that compatibility directory.

Any promoted archive wrapper must continue to describe the delivered engineering portion only. The transferred scope includes unfinished implementation and computational qualification, including T09 inference undercoverage, T14's participant-specific route and T20 version authority, structured logging and operations. The decision must not describe all engineering as complete or waive those inherited obligations.
