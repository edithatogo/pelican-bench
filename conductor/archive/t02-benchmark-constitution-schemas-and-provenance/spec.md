# T02: Benchmark constitution, schemas and provenance — engineering scope

## Overview

Versioned contracts, provenance and recovery/comparison tooling, including a bounded hosted recovery workflow and independently checked source-archive recovery.

## Approved engineering scope

The 15 December 2026 steward decision separates this completed bounded engineering scope from the unchanged acceptance carried by [T22](../../tracks/t22-contract-operational-acceptance/index.md). P0–P3 completion here concerns software contracts, inspectable implementation, adversarial/synthetic verification and the evidence-preserving engineering handoff. It does not close the original wider stable-release, scientific, human or production criteria.

Evidence remains E2 (fixture-verified). All original specifications, plans, metadata and unfinished requirements are retained byte-for-byte in the successor; package criteria and original issue identities are bound by [`acceptance-transfers.json`](../../acceptance-transfers.json).

## Acceptance successor

Appoint a backup contract steward, retain an independently witnessed operational recovery of an actually published package against its matching prior receipt, and pass stable-release gates. A development source archive or a workflow definition does not supply that operational evidence.

The original parent and phase issue numbers remain attached to this engineering scope. Superseded unfinished packages are transferred, not marked scientifically complete. The five release blockers retain their exact criteria and states.

## Receiving gate

This local archive implementation is conditional on the complete harness and protected receiving CI. No merged or published receipt is inferred from a local status file.
