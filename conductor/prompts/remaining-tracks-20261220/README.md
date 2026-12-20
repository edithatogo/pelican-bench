# PelicanBench: remaining-track implementation plan

**Dispatch snapshot: 20 December 2026.** This directory contains 19 standalone Ponytail prompts for the unfinished tracks in `edithatogo/pelican-bench`. The plan records the agreed implementation priorities and acceptance boundaries; current track records remain the source of truth.

The registry was reconciled against main at [`06713ef8a630492d5d27075365a7b7fec863acd3`](https://github.com/edithatogo/pelican-bench/commit/06713ef8a630492d5d27075365a7b7fec863acd3). See the [current track registry](../../tracks.md) and [companion Conductor index in repository-standards](https://github.com/edithatogo/repository-standards/blob/main/conductor/index.md). The companion plan uses the same `conductor/prompts/remaining-tracks-20261220/` location and becomes discoverable there when received.

## Using the prompts

1. Refresh remote main, open PRs, current track records and path ownership. Read [AGENTS.md](../../../AGENTS.md), the [Conductor index](../../index.md) and [workflow](../../workflow.md). Current instructions, plans, metadata and verified evidence take precedence over this dated snapshot.
2. Use the complete linked prompt for the selected track. Each invokes `$ponytail full` and the existing Conductor implementation and review workflow. Read the available specification, plan, metadata and linked receipts; follow the repository's actual entry documents where a generic filename is absent.
3. Keep one writer per overlapping path and preserve the designated integrator. Group related tasks into a coherent, independently receivable work package and extend a compatible owned candidate. The focused-PR wording does not require a new PR for each track or task.
4. Implement authorized remaining work, run required native checks, obtain independent review, repair on the same candidate and retain actual results. Return the source/PR, changed scope, evidence, unresolved gates and integration readiness. The designated integrator handles protected merges, branch pruning and archival.
5. Refresh actual acceptance before reporting completion. Retain failed and missing evidence. If a track has already completed, verify the outcome and return a no-op; otherwise name the remaining gate and responsible next action.

Use existing approved environments and free public runners. Existing access, privacy, rights, spend and publication limits continue to apply. Preparation may proceed in parallel when paths and dependencies are disjoint; operational or scientific acceptance still requires the owning track's evidence.

## Dispatch order and dependencies

This is a priority order, subject to current track contracts and ownership. Preparation for later acceptance work can proceed earlier where it does not overlap another writer.

| Priority | Tracks | Handoff and acceptance boundary |
|---|---|---|
| 1. Maintenance and reproducibility | [T20](T20.md), [T12](T12.md) | Continue existing producer/consumer receiving work with repository-standards F03/F05/F06 and the Conductor cycle. Refresh historical PR #266/#626/#638 handoffs before acting; retain the current integration owner. |
| 2. Scoring and defensive assurance | [T06](T06.md), [T14](T14.md), [T17](T17.md) | Reuse shared scoring, parser, repair and fixture components. Sequence overlapping changes; preserve compatibility and independent/empirical qualification gates. |
| 3. Reproducible campaigns | [T10](T10.md), then [T08](T08.md) and [T09](T09.md) | Establish admitted inputs and actual runner evidence before relying on task difficulty or statistical results. Preserve frozen allocation, failed canaries and predeclared coverage diagnostics. |
| 3. Application and temporal extensions | [T15](T15.md), [T16](T16.md), [T21](T21.md) | Build on qualified adapters and campaign inputs; keep static, trajectory and temporal evidence distinct. |
| 4. Empirical and operational acceptance | [T07](T07.md), [T22](T22.md), [T23](T23.md), [T24](T24.md), [T25](T25.md), [T26](T26.md), [T27](T27.md) | Prepare available packages now. Human ratings, independent recovery, permissions, namespace ownership, live services and participant/accessibility evidence close only their own actual gates. T26 qualification precedes reliance on production collection in T27/T07. |
| 5. Publication | [T19](T19.md) | Prepare reproducible publication artifacts; external publication follows actual acceptance and the existing owner approval. |

## Acceptance and current status

The registry baseline is **28 tracks: nine complete within their recorded scope and 19 in progress**. All P0/P1 phases are recorded complete. This plan includes the 19 unfinished tracks and leaves the registry, phase metadata, release blockers and completed engineering scopes unchanged.

The current [evidence status](../../status.md), [release blockers](../../release-blockers.json) and [acceptance transfers](../../acceptance-transfers.json) remain authoritative. T22–T27 retain acceptance work transferred from completed engineering scopes T02, T03, T04, T05, T11 and T18. Fixture passes and prepared services do not supply missing human, prospective, independent or production evidence.

## Standalone prompts

| Prompt | Track | Registry snapshot | Conductor track directory |
|---|---|---|---|
| [T06](T06.md) | Deterministic SVG integrity and structural scoring | P2 partial; P3 planned | [t06-deterministic-svg-integrity-and-structural-scoring](../../tracks/t06-deterministic-svg-integrity-and-structural-scoring/) |
| [T07](T07.md) | Semantic judges and human calibration | P2 partial; P3 planned | [t07-semantic-judges-and-human-calibration](../../tracks/t07-semantic-judges-and-human-calibration/) |
| [T08](T08.md) | Dynamic animal and mobile-object task grammar | P2 partial; P3 planned | [t08-dynamic-animal-and-mobile-object-task-grammar](../../tracks/t08-dynamic-animal-and-mobile-object-task-grammar/) |
| [T09](T09.md) | Statistics, uncertainty and Pelicanmaxxing | P2 partial; P3 planned | [t09-statistics-uncertainty-and-pelicanmaxxing](../../tracks/t09-statistics-uncertainty-and-pelicanmaxxing/) |
| [T10](T10.md) | Reproducible runner and model adapters | P2 partial; P3 planned | [t10-reproducible-runner-and-model-adapters](../../tracks/t10-reproducible-runner-and-model-adapters/) |
| [T12](T12.md) | CI/CD, supply chain and Entire provenance | P2 partial; P3 planned | [t12-ci-cd-supply-chain-and-entire-provenance](../../tracks/t12-ci-cd-supply-chain-and-entire-provenance/) |
| [T14](T14.md) | Diagnosis, repair and edit locality | P2 partial; P3 partial | [t14-diagnosis-repair-and-edit-locality](../../tracks/t14-diagnosis-repair-and-edit-locality/) |
| [T15](T15.md) | Agentic drawing environments and application adapters | P2 partial; P3 planned | [t15-agentic-drawing-environments-and-application-adapters](../../tracks/t15-agentic-drawing-environments-and-application-adapters/) |
| [T16](T16.md) | Trajectories, self-learning and skill acquisition | P2 partial; P3 planned | [t16-trajectories-self-learning-and-skill-acquisition](../../tracks/t16-trajectories-self-learning-and-skill-acquisition/) |
| [T17](T17.md) | Security, adversarial testing and scorer challenge | P2 partial; P3 planned | [t17-security-adversarial-testing-and-scorer-challenge](../../tracks/t17-security-adversarial-testing-and-scorer-challenge/) |
| [T19](T19.md) | Substack, arXiv and scholarly publication | P0–P2 complete; P3 planned | [t19-substack-arxiv-and-scholarly-publication](../../tracks/t19-substack-arxiv-and-scholarly-publication/) |
| [T20](T20.md) | Maturity, drift, releases and maintenance | P2 partial; P3 planned | [t20-maturity-drift-releases-and-maintenance](../../tracks/t20-maturity-drift-releases-and-maintenance/) |
| [T21](T21.md) | Video, animation, 3D and cross-application transfer | P2 and P3 planned | [t21-video-animation-3d-and-cross-application-transfer](../../tracks/t21-video-animation-3d-and-cross-application-transfer/) |
| [T22](T22.md) | Contract operational acceptance | P0–P2 complete; P3 partial | [t22-contract-operational-acceptance](../../tracks/t22-contract-operational-acceptance/) |
| [T23](T23.md) | Ontology empirical and namespace acceptance | P0–P2 complete; P3 partial | [t23-ontology-empirical-and-namespace-acceptance](../../tracks/t23-ontology-empirical-and-namespace-acceptance/) |
| [T24](T24.md) | Commentary permission and empirical acceptance | P0–P2 complete; P3 partial | [t24-commentary-permission-and-empirical-acceptance](../../tracks/t24-commentary-permission-and-empirical-acceptance/) |
| [T25](T25.md) | Source admission and temporal acceptance | P0–P2 complete; P3 partial | [t25-source-admission-and-temporal-acceptance](../../tracks/t25-source-admission-and-temporal-acceptance/) |
| [T26](T26.md) | Hosted deployment and operational acceptance | P2 partial; P3 planned | [t26-hosted-deployment-and-operational-acceptance](../../tracks/t26-hosted-deployment-and-operational-acceptance/) |
| [T27](T27.md) | Participant and accessibility acceptance | P0–P2 complete; P3 partial | [t27-participant-and-accessibility-acceptance](../../tracks/t27-participant-and-accessibility-acceptance/) |

## Source and maintenance

The prompts reproduce the corresponding sections of the supplied `pelican-bench-remaining-track-prompts.md`, from the 20 December 2026 prompt pack. The source archive was `ponytail-39-track-prompts.zip` (SHA-256 `5ddcc583ae0e618fe8fe355d4414e59c0cefa16b0a33036570986da2632b1d63`). This repository holds its own prompts; the companion repository holds the other set. Combined download documents are not duplicated here.

Refresh current track evidence and ownership at dispatch. Historical PR numbers and counts identify prior handoffs, not fresh status claims. A later plan revision should update this index while retaining the original prompt snapshot or recording its replacement explicitly.
