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
