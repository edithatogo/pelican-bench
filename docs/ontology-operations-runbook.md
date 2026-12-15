# Ontology operations and recovery

The benchmark steward owns the ontology versions and promotion decision. Agent review
can find implementation defects, prepare mappings and execute fixtures. It does not supply
expert approval of anatomy/vehicle feature tiers or empirical inter-annotator validation.

## Input and resource contract

Ontology files are limited to 1 MiB and 64 nested JSON levels. Concept, relation,
competency-question and feature arrays accept at most 4,096 entries each. Identifiers are
nonempty strings of at most 256 characters with no padding or control characters.
Duplicate JSON members and duplicate identifiers are rejected before they can replace a
definition. Feature tiers retain the existing six-tier vocabulary; conflicting repeated
feature declarations fail instead of silently overriding one another.

Inheritance validation uses iterative traversal, so deep valid graphs do not depend on
Python's recursion limit. A 2,001-concept forward chain and a cycle of the same size are
regression cases. The retained timing measurement is local environment evidence, not a
cross-machine performance guarantee.

Competency cases require actual Boolean expectations and complete string identifiers.
Malformed or empty case sets cannot count as successful negative validation. Existing
positive and negative public cases retain their previous results.

## Verification and compatibility

```bash
python -m pytest -q tests/edge/test_ontology_boundaries.py \
  tests/test_ontology_taskgen.py tests/test_interoperability.py \
  tests/contract/test_ontology_shacl_runner.py
python scripts/validate_ontology_shacl.py
bash scripts/harness.sh
```

The SHACL command requires the optional genuine engine; absence is a blocked check rather
than conformance. Existing shape bytes and normative JSON files remain unchanged.
The 15 December hardening comparison preserves all seven canonical source hashes,
JSON-LD export hashes and inherited feature profiles:
[`t03-ontology-hardening-compatibility.json`](../benchmark/evidence/completion-2026-12-15/t03-ontology-hardening-compatibility.json).

## Migration, incidents and archival

Apply the existing [release compatibility policy](release-policy.md) to any proposed
concept, relation or tier change. Retain old ontology bytes and their versioned task
commitments. A proposal needs its source rationale, licence/namespace decision,
competency differences, held-out validation and an explicit promotion decision before it
can affect normative tasks or scores. A parsing defect requires a regression case and a
before/after comparison on all retained normative representations.

On an invalid or conflicting ontology, stop the affected export or evaluation, preserve
the exact input and diagnostics, and restore the last supported tagged ontology bytes.
Record any changed interpretation through a new version and a correction notice; do not
rewrite historical outputs. The T02 tagged recovery command verifies historical contract
bytes, but does not establish a completed ontology release or independent review.

## Remaining acceptance evidence

The namespace is still `registration-planned`. Registration requires reviewed resolver
rules and evidence that the public resolver serves the intended versioned target. The
repository's existing planned identifier must not be advertised as already registered.
Expert feature-tier approval, actual human annotation agreement, resolver registration
and independent operational acceptance remain open. These requirements prevent T03
archival despite completion of the bounded parser repairs.
