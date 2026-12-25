# T22: Acceptance plan

## Scope and evidence

This is the active acceptance successor of T02. The complete original sources are retained beside this plan with immutable hashes. This transfer preserves requirements and evidence; it does not claim new scientific or production qualification. The original phase states are carried forward, including every incomplete phase. Prior complete P0–P2 records describe inherited engineering evidence only.

## Remaining acceptance

Appoint a backup contract steward, retain an independently witnessed operational recovery of an actually published package against its matching prior receipt, and pass stable-release gates. A development source archive or a workflow definition does not supply that operational evidence.

## Preserved original unfinished plan tasks

The task text below is reproduced verbatim from the approved baseline. Historical statements remain visible; any later resolution must have a separately dated receipt and cannot erase the original obligation.

- [ ] Task: Phase verification and stable-release checkpoint. Blocked on appointment of a backup contract steward and an independently executed archive-recovery rehearsal against a tagged release.
- [!] A backup contract steward, independently witnessed operational recovery and an actual published package with a matching prior receipt remain outstanding. The source-archive rehearsal does not close those requirements.

## Preserved conditional specification tasks

- [ ] At a real Rust benchmark-runner/API input/output boundary, first pin an independently consumed, versioned DTO and check if the existing representation is sufficient.
- [ ] If a concrete Rust consumer requires JSON, compare Serde-derived DTOs behind a separate optional adapter with the current format and avoid adding Serde to the minimal scoring core.
- [ ] Validate malformed/oversize inputs, schema versions, exact IDs and content hashes, SVG/source lineage and scorer claims with independent corpus tests. A JSON round trip is not an assessment of drawing or scientific scoring quality.
- [ ] Record a no-go without creating a new dependency if no consumer exists; no evidence or prior track completion changes from this note.

The Rust/Serde tasks apply only at the concrete consumer boundary described above. The no-consumer outcome must be a recorded no-go; this transfer creates no new Rust dependency or scoring claim.

## Receiving and closure

- [ ] Retain independent acceptance evidence for every applicable outstanding requirement above.
- [ ] Run the complete repository harness and protected receiving checks for the actual revision; retain the receipts.
- [ ] Verify original package criteria, detailed protocols and release-blocker criteria before proposing P3 closure.

No successor P3 is complete. Future closure requires its own evidence and authorized decisions. The engineering archive is received only after the approved implementation, independent review, full harness and protected CI gates pass.

## Operational preparation — 21 December 2026

This dated preparation receives the [reviewed T22 handoff](https://github.com/edithatogo/pelican-bench/issues/215#issuecomment-7886015894) into the active plan. The source reviewed is [`6700393b234adc7569ee4e89fbe1d5c6ac94e639`](https://github.com/edithatogo/pelican-bench/commit/6700393b234adc7569ee4e89fbe1d5c6ac94e639). The current issues remain [T22/P3 #215](https://github.com/edithatogo/pelican-bench/issues/215) and [T22 #216](https://github.com/edithatogo/pelican-bench/issues/216); no overlapping T22 PR was found during the ownership refresh. P0–P2 remain inherited engineering evidence, P3 remains partial, and E2 is unchanged.

The GitHub Releases collection returned no releases at this observation. No matching published package, prior package receipt, independent witness or backup appointment was identified in the refreshed T22 records. This does not rule out a package at another authorized archive. The [source-recovery receipt](../../../benchmark/evidence/completion-2026-12-15/t02-tagged-source-recovery.json) and [hosted observation](../../../benchmark/evidence/requested-track-followup-2026-12-15/t02-hosted-recovery-initial-head.json) expressly retain their source-archive and E2 limits; they do not establish published-package or independent human acceptance.

### Conditional Rust decision

**No Serde adoption at the reviewed source and scope.** The [workspace](../../../Cargo.toml) contains two libraries: [`conjunctive_success(&[bool])`](../../../crates/pelican-core/src/lib.rs) and [`preflight_safe(&str)`](../../../crates/pelican-svg/src/lib.rs). The [lockfile](../../../Cargo.lock) contains only these local packages. No independently consumed, versioned Rust JSON DTO boundary is recorded in this checkout. Reassess when a concrete consumer, versioned boundary and JSON requirement are supplied; all inherited validation, lineage and scientific-scoring obligations remain binding when applicable. This records the current no-consumer outcome without changing the preserved historical checklist or adding a dependency.

### Decisions and evidence still required

| Decision | Responsible role | Required evidence or next action |
|---|---|---|
| Eligible recovery target | Release authority / benchmark steward | Select an authorized, actually published package and profile. Retain immutable publication identity, tag, source commit/tree, matching distribution version, complete inventory, original producing run/attempt and matching prior verification, QA and publication receipts. |
| Independent exercise | Benchmark steward and accepting participants | Confirm the operator and independent witness, their acceptance and basis of independence, approved environment, execution scope and accountable incident contact. Agent review and a separate CI runner do not supply the required human witness. |
| Backup stewardship for P3 closure | Benchmark steward | Appoint a real backup; record accepted authority, archive access and demonstrated restore competence. The current backup remains unappointed. This is a P3 closure gate, not an additional prerequisite to every otherwise authorized witnessed rehearsal. |
| Original evidence custody | Archive custodian / benchmark steward | Identify permanent storage and independent access for original bytes, receipts, logs and applicable attestations. Select an isolated restore target and approved last-known-good rollback target. |
| Stable-release acceptance | Release authority and existing linked-track owners | Retain exact revision/profile gates and all unchanged operational, empirical and independent reproduction evidence. |

The current [release workflow](../../../.github/workflows/release.yml) configures 30-day retention for its build handoff and publication-receipt artifacts. The custodian must retain required original evidence before expiry; the configuration does not establish that a particular artifact is available.

### Recovery procedure to qualify for the selected package

Reuse the [release input verifier](../../../scripts/check_release_inputs.py), [publisher preview](../../../scripts/publish_github_release.py), [clean-clone tooling](../../../scripts/verify_clean_clone.sh) and [contract operations runbook](../../../docs/contract-operations-runbook.md). No new recovery framework is required for this preparation. The steps below have not been executed against a published package.

1. Acquire original published bytes and independently retained prior receipts. Record publication identity, retrieval origin/time, inventory and receipt hashes. Admit only the authorized matching package, source, tag and version; retain missing or conflicting evidence as a failure.
2. Specify and qualify bounded restoration for that package. No dedicated published-package downloader/restorer is qualified by this preparation. Restore the complete original `dist` layout, including nested evidence/publication paths from the complete-release archive and both checksum manifests. Flattened top-level assets alone are insufficient. Preserve original bytes, keep prior receipts and new logs outside the recovered inventory and clean source checkout, and do not rebuild or reseal historical evidence.
3. Independently establish agreement between selected tag, checked-out HEAD, prior receipt commit and recorded source tree, with full clean history and authenticated original producing run/attempt. For an original `pelican-release-handoff/2` receipt, use the existing verifier:

```bash
python3 -I -S "$T22_REVIEWED_TOOL_SOURCE/scripts/check_release_inputs.py" verify \
  --root "$T22_SOURCE" \
  --repository edithatogo/pelican-bench \
  --commit "$T22_RELEASE_COMMIT" \
  --tag "$T22_RELEASE_TAG" \
  --run-id "$T22_ORIGINAL_BUILD_RUN_ID" \
  --run-attempt "$T22_ORIGINAL_BUILD_ATTEMPT" \
  --asset-directory "$T22_RECOVERED_DIST" \
  --receipt "$T22_PRIOR_HANDOFF"
```

All values must come from admitted original evidence and approved paths. Keep the reviewed verifier source separate from downloaded data and the prior handoff outside the recovered inventory. Original producing run identifiers must not be replaced with the rehearsal's identifiers. Other valid historical receipt formats require their version-appropriate reviewed verifier; do not convert or regenerate the original receipt to force acceptance.

4. Where existing approved GitHub access is available, the publisher's default preview can compare intended asset names, lengths and digests using both recovered `dist` and `dist/complete-release` directories. Require separately verified publication identity and `missing_assets: []`. Its result remains `dry-run`, and a zero exit can describe missing publication or assets. The preview alone is not acceptance; do not add `--execute` or invoke package construction or `seal` as recovery evidence.
5. Qualify and perform the selected version's archived contract/fixture replay, complete inventory comparison, clean-clone/harness and required hosted checks. Retain original and observed receipt hashes, outputs, failures, environment and exact source/profile identities. Obtain the real operator and independent witness attestation, including discrepancies. Preserve machine-generated E2 and false independence claims.
6. Retain the separate stable-release checkpoint. An authorized matching published alpha may support recovery without closing stable acceptance. The ordinary harness checks `v0.4-alpha`; retain the actual result of the separate `release-readiness --profile v1.0` check when its prerequisites are available.

The [current release policy](../../../docs/release-policy.md) records the historical 0.4 distribution / `v0.6.0-alpha.1` mismatch and prohibits retroactive qualification. Historical tag/push instructions do not authorize a new publication. The [release-blocker registry](../../release-blockers.json) still records RB-01–04 partial and RB-05 complete. Its v1.0 closure criteria and cross-track owners remain unchanged.

### Incident, rollback and integration boundary

Follow the existing [contract operations runbook](../../../docs/contract-operations-runbook.md) and [operational procedures](../../../docs/operational-procedures.md): freeze the affected release, preserve bytes and receipts, classify score compatibility, restore the approved last-known-good contract, add regression evidence and a migration/bridge decision, and issue a correction when downstream users are affected. Retain historical results and original receipts. No person is appointed by this preparation.

This increment changes the active T22 plan only. The existing integrator retains protected merge, branch pruning and archival. Native validation and actual receiving checks must be recorded for the candidate before calling the preparation received. The original operational and stable-release tasks above remain open; score compatibility is unchanged.
