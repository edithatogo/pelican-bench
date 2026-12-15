# Contract operations runbook

The benchmark steward owns task, output, score, run, verification and release-package contracts.
The same role authorizes releases and retains their immutable records. No backup contract steward
is currently appointed, so independent operational resilience remains unproven.

## Contract incidents

Treat acceptance of an invalid contract, rejection of a valid released contract, provenance
mismatch or silent score reinterpretation as P0. Freeze the release, preserve affected bytes and
receipts, classify score compatibility and restore the last known good contract. Resolution
requires a regression fixture, an explicit migration or bridge decision, the full harness and a
correction notice when downstream users may be affected.

Do not repair historical results in place. A corrected interpretation creates a new version and
retains the original receipt. Security containment may disable a reader immediately, but removal
of a supported contract still follows the release-policy compatibility and deprecation rules.

## Archive and recovery

Released schemas, content-addressed manifests, verification receipts and migration evidence are
retained permanently in Git history and release archives. Recovery starts from a tagged schema
and its matching receipt, verifies hashes before parsing, and replays the bridge against retained
fixtures. A current generator is not evidence for an earlier release unless its output matches
the archived hash.

The executable operational invariants live in
`benchmark/evidence/snapshots/contract-operations.json` and are checked by the contract test
suite. This repository evidence validates the procedure, not sustained multi-operator use.

## Tagged source recovery rehearsal

The bounded rehearsal restores selected contracts from an existing tag without executing
historical Python code or regenerating historical schemas with the current generator:

```bash
python scripts/rehearse_contract_recovery.py \
  --root . \
  --tag v0.6.0-alpha.1 \
  --expected-commit 9495e8b1890f48632c52ed732bd0fbe73ac300dd \
  --output artifacts/t02-tagged-recovery
```

Use a new output directory for each execution. The command rejects a moved tag, verifies
every selected file against its Git blob identifier before restoration, records SHA-256
hashes, checks the archived schemas, and validates retained public task and historical
fixtures against those archived schemas. Missing required-field mutations must fail.
Archive links, devices, traversal paths, unexpected or duplicate members, omitted files,
and oversized inputs are rejected before restoration. External schema resolution is forbidden.

The 15 December 2026 local execution restored 19 files, checked 16 schemas, accepted
33 retained fixture records and rejected all 33 missing-required-field variants. Its
receipt is
[`t02-tagged-source-recovery.json`](../benchmark/evidence/completion-2026-12-15/t02-tagged-source-recovery.json).

This is recovery from a fresh source archive of a real tag. The remote repository had no
published GitHub releases when checked; this execution therefore cannot establish recovery
of an earlier published release package or its independent verification receipt. A backup
contract steward is still unappointed, and no independent human recovery witness is recorded.
T02 remains open until those operational acceptance requirements have actual evidence.
