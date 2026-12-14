# T13: Public explorer and result explanation

## Overview

Provide inspectable benchmark results, with a prospective path to side-by-side
outputs, overlays, contact sheets, timelines, score explanations and blinded voting.

## Current prototype boundary

The static explorer under `hf/space/` reads local scorecard JSON and runner results
JSONL, filters by task, model and recorded outcome, and displays the original JSON.
It retains unscored failed trials and labels imported scores and evidence levels as
reported values. Imports are bounded to 2 MB and 1,000 records. Files remain in the
browser; the viewer neither executes SVG nor verifies provenance.

Canonical local SVG evaluation remains the existing `pelicanbench.explorer.evaluate`
API. The former hosted evaluation callback has been replaced by static inspection,
with no second scorer or Python server. The native canvas remains a separate
prototype. Rich visual comparisons and blinded voting are prospective capabilities;
this viewer does not collect study responses or establish human usability.

Contract checks use actual canonical fixture scorecards. The existing scene-fixtures
workflow runs a loopback browser smoke with its locked Playwright installation and
retains screenshots and an E2 technical report. Deployment and human usability
validation still require their own evidence; configured CI is not a claim that an
external publication or human evaluation has occurred.

## Why this track exists

This track is a separately testable capability in the PelicanBench programme. It must remain usable for the V1 MVP while preserving a path to calibrated and hardened research infrastructure.

## MoSCoW requirements

### Must

- Define versioned inputs, outputs and acceptance evidence.
- Preserve rights, security, provenance and sealed-set boundaries.
- Include deterministic fixtures or an explicit externally blocked state.
- Link implementation evidence, tests and GitHub phase issues.

### Should

- Expose an implementation-independent interface.
- Quantify uncertainty, failure modes and comparability impact.
- Integrate with the shared ontology, manifest and registry contracts.

### Could

- Add experimental Rust, Mojo, WASM, OpenEnv or live-provider backends.
- Support public visualisation and scholarly outputs.

### Won't in V1

- Claim maturity without independent validation.
- Redistribute rights-restricted historical material.
- Allow agents to autonomously alter normative scoring from sealed results.

## Acceptance criteria

- P0 documents contracts, options, recommendation, decision and risks.
- P1 produces an executable or inspectable vertical slice.
- P2 demonstrates validation, adversarial or reproducibility evidence.
- P3 meets stable-release security, performance, migration and operational gates.

## Architecture

```mermaid
flowchart LR
    C[Contract] --> F[Fixture / source]
    F --> I[Implementation]
    I --> V[Verification]
    V --> E[Evidence and manifest]
    E --> R[Release / publication]
```

## Dependencies

Shared schema and provenance contracts in T02; governance and workflow in T00; release/drift policy in T20.

## Out of scope

Unreviewed production claims, hidden paid execution and silent changes to public benchmark meaning.
