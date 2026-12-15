# Hosted tagged contract recovery

The read-only `Tagged contract recovery` workflow replays the existing T02
source-archive rehearsal on fresh Ubuntu and macOS runners. It needs no provider
account, release publication, private credential or paid compute configuration.
The workflow runs for relevant pull requests and receiving `main` changes, and
can also be dispatched manually.

## What the job establishes

Each job checks out the repository with its historical tags, installs the
reviewed lock, and runs the unchanged recovery implementation against
`v0.6.0-alpha.1` at commit
`9495e8b1890f48632c52ed732bd0fbe73ac300dd`.
The existing command verifies Git object identities before restoring any files,
checks 16 archived schemas and replays 33 valid and 33 malformed records.

`scripts/compare_contract_recovery.py` then compares the observed receipt with
the committed reference. The reference SHA-256 is pinned in the workflow as
`0484b777a8ed0e71ce94b6df9c8fd37700809973fba82685c7432908357cf783`.
The tag, commit, tree, archive, script, all 19 file identities and fixture
results must match. A changed reference, missing field, changed Boolean claim
or promoted evidence level fails comparison. Different environment records are
retained, rather than treated as byte-identity differences.

Artifacts retain the recovered archive and files, the observed receipt,
comparison and logs. The comparison records the GitHub source revision, run,
attempt, workflow reference and runner OS when executing in Actions. A workflow
file is preparation; a successful run and its actual artifacts establish the
hosted reproduction result.

## Local reproduction

Use a new output directory on each run:

```bash
python scripts/rehearse_contract_recovery.py \
  --root . \
  --tag v0.6.0-alpha.1 \
  --expected-commit 9495e8b1890f48632c52ed732bd0fbe73ac300dd \
  --output artifacts/t02-hosted-recovery-local
python scripts/compare_contract_recovery.py \
  --reference benchmark/evidence/completion-2026-12-15/t02-tagged-source-recovery.json \
  --reference-sha256 0484b777a8ed0e71ce94b6df9c8fd37700809973fba82685c7432908357cf783 \
  --observed artifacts/t02-hosted-recovery-local/receipt.json \
  --output artifacts/t02-hosted-recovery-local-comparison.json
```

## Acceptance boundary

This job can establish that the historical source contracts reproduce in
separate hosted environments. It retains the E2 source-recovery scope. It does
not appoint the backup contract steward, create an independent human witness,
or recover an actual previously published release package against its prior
receipt. Those existing T02 operational requirements remain recorded in
[the contract operations runbook](contract-operations-runbook.md).
