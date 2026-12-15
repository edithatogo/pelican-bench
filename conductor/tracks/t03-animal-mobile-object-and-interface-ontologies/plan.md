# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `benchmark/ontologies`, `src/pelicanbench/ontology.py`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `benchmark/ontologies`, `src/pelicanbench/ontology.py`.

## P2 Validated

**Phase state:** `complete`
**Evidence level:** `E2` fixture-verified

- [x] Task: Export stable JSON-LD identifiers and feature requirement tiers.
- [x] Task: Add SHACL shape definitions and executable competency-case fixtures.
- [x] Task: Add an explicit UOGTO/HPO/w3id interoperability profile with no automatic semantic imports or false resolver claim.
- [x] Task: Execute unchanged SHACL shapes with a genuine optional engine and non-vacuous positive/negative fixtures. Implementation: `08a8402`; hosted validation at `359fee7`; evidence: `docs/code-only-delivery-20260831.md`.
- [!] Task: Complete expert review of necessary, diagnostic and optional feature tiers.
- [!] Task: Register and independently verify the persistent w3id namespace after its target, licence and version policy are reviewed.
- [!] Task: Complete empirical inter-annotator validation of ontology-driven questions using actual human annotations.

**Current limitation:** JSON-LD, genuine execution of existing SHACL shapes, competency fixtures and namespace-governance checks are E2; w3id registration, expert review and empirical human validation remain open. Engine execution does not qualify additional shape semantics or a normative release.

## P3 Hardened

**Phase state:** `partial`

- [x] Task: Meet the bounded component performance, fuzzing, security and supply-chain budgets at E2. Duplicate identifiers, malformed competency expectations, oversized/deep JSON and recursive inheritance are covered by `tests/edge/test_ontology_boundaries.py`. Targeted validation, the complete local harness and separate engineering reviews passed; see `receiving-correction-review.json`.
- [x] Task: Complete bridge, migration and deprecation policy. The existing release policy is applied in `docs/ontology-operations-runbook.md`; canonical source/export compatibility is retained in `benchmark/evidence/completion-2026-12-15/t03-ontology-hardening-compatibility.json`. No normative ontology or task commitment changed.
- [~] Task: Validate operational ownership, incident response and archival. Recovery/incident procedures are explicit in `docs/ontology-operations-runbook.md`; actual expert review, resolver registration and independent operational evidence remain outstanding.
- [ ] Task: Phase verification and stable-release checkpoint.

## Requested-track follow-up review — 15 December 2026

- [x] Reject unknown competency references before evaluating logical compatibility; preserve all canonical ontology exports and cases. Evidence: `docs/requested-tracks-review-2026-12-15.md` and `benchmark/evidence/requested-track-review-2026-12-15/review.json`; complete implementation harness `HARNESS_OK` (1,857 passed, two optional skips).
