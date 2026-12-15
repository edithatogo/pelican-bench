# Portable collection operations V2

This opt-in extension adds operator-controlled recovery and managed local copy erasure to the existing synthetic collection service. It does not provide a participant identity service, a public server, recruitment, collection authority or a restore operation. The original V2 core, HTTP adapter, browser assets, frozen protocols and governance decisions remain unchanged.

## Separate authenticated store profile

`HumanCollectionOperationsV2` creates a new owner-only directory using the existing V2 transaction and response contracts, then binds the `pelicanbench.human-collection-operations.v2` profile and its copy inventory into authenticated configuration. Its state authenticator includes both new inventory tables. The unchanged base class rejects this profile, so opening an operations store through `HumanCollectionV2` cannot bypass managed erasure. Existing V2 directories are not automatically converted.

All original authorization, consent, assignment ownership, stage ordering, immutable responses, withdrawal windows, rollback anchors and storage permissions still apply. Raw recruitment identifiers are not accepted. The application process, its keys and the filesystem owner retain the existing trusted boundary.

A reopen requires an independently retained anchor through `expected_anchor`. Obtain it with the operator-only `operations_checkpoint` method and retain it outside the database and managed copies. Each modifying transaction also writes an authenticated, chained before/after checkpoint to the owner-only sibling directory `<store-name>-operations-journal`. This directory sits outside the SQLite backup and managed-copy scope. Records bind the operations profile, study manifest and absolute store location; they contain keyed commitments, not participant references, responses or bearer tokens.

The journal record is written and fsynced before SQLite commits, under the same writer lock. Before any cleanup or admitted operation, the service authenticates the complete journal and requires its final checkpoint to match the current database exactly. On reopening, the independently retained anchor must be one of that authenticated chain's checkpoints. The live instance retains that anchor as a minimum, then advances its in-memory minimum to every newer committed checkpoint it verifies under the writer lock. Every later operation must find this retained checkpoint in the journal as well; opening the service once does not discard the rollback protection. A committed transaction can therefore be recovered after process loss even when the operator retained only its preceding checkpoint. No fresh checkpoint from the interrupted process is needed. The journal is bounded to 8,192 records of at most 8 KiB each; exhausting it refuses further modifying operations.

A journal ahead of an uncommitted database is ambiguous: the service refuses access and automatic cleanup rather than choosing a version. Partial writes, invalid signatures, missing records, unsafe journal files and rollback of the database alone also cause refusal. There is no automatic journal reset, truncation, restore or adoption path. These ambiguous failures require accountable operational reconciliation outside this API. If the independently retained checkpoint is still old, coordinated rollback of both SQLite and the journal to that already anchored state is undetectable without a newer independent checkpoint. Independent custody and regular checkpoint retention remain necessary; the journal is not an external monotonic authority.

The checkpoint method verifies authenticated database state and its journal head without performing filesystem cleanup. An authorized operator can therefore retain the committed anchor while a copy is awaiting deletion, provided that checkpoint is unambiguous. It exposes no response text, participant reference or bearer token. It is not independent custody or a substitute for operational secret management.

## Recovery without resetting consent

`reissue_invitation` requires the existing operator capability and an already enrolled, nonwithdrawn opaque participant reference. It rotates an invitation before consent, including an expired or lost invitation, while retaining the original assignments. The old invitation stops working. It cannot create a new enrollment, change allocations or substitute for acceptance of the exact consent document.

`recover_grant` requires the same operator authority and an existing consent within its original withdrawal window. It atomically replaces the session and withdrawal capabilities, revoking both old capabilities. The existing consent, accepted-at time, response locks, blind-prefix prerequisites and withdrawal deadline remain unchanged. The replacement session expires at the earlier of the normal session limit and that original deadline. Recovery fails for an unknown or withdrawn subject, changed consent, backwards time or an elapsed window.

The operator must verify the identity and secure delivery of the recovered capability separately. Possession of the operator capability does not establish a participant's identity or comprehension. Raw grants are returned once in memory; neither the copy inventory nor public qualification receipts retain them. No operator network route is added, and the existing HTTP policy remains loopback-only and disabled by default.

## Managed exports and backups

`create_managed_copy` creates either an export using the existing response validator or a SQLite snapshot containing the authenticated store. Files are written under the service's private `managed-copies` directory, with owner-only permissions and exclusive creation. Names contain an opaque generated identifier and a keyed ownership signature. Callers do not supply filesystem paths.

Each copy records its kind, prefixed SHA-256 digest, byte length, lifecycle state and keyed subject tags. These records are covered by the same authenticated transaction state as participant authorization. Backup subject tags cover all participants in the snapshot; export tags cover the exported rows. Copy creation and registration hold the same SQLite writer transaction used for withdrawal, so registration cannot race past a captured deletion inventory.

The qualified resource profile permits at most 32 present copy files, 512 lifetime inventory records, 128 MiB per copy and 256 MiB of active/pending registered payloads. These are bounded local controls, not qualification for a larger study or long-term archival service.

A copy containing a withdrawing participant is invalidated as a whole. The active store retains other participants' rows; an operator can make a fresh copy of those remaining rows after erasure completes. The immutable older copy is not rewritten and represented as its former snapshot.

## Erasure and interrupted operations

Withdrawal first commits active-row deletion, revocation and the managed-copy erasure intent together, with its forward checkpoint retained in the separate journal. It then deletes the registered files. A process loss before unlink leaves the file present and the intent committed. A process loss after unlink but before the completion record leaves a durable pending intent; replay accepts verified absence and finishes that intent. Both cases recover using the preceding independent checkpoint and authenticated journal. Already-authorized erasure can finish after the original withdrawal deadline. This does not authorize a new expired request or revive access.

Every inherited ordinary transaction reconciles pending erasure before admitting invitation, view, submission or export work. A withdrawal can still erase active payloads and queue its intent when a registered file is damaged; copy completion remains blocked and the call reports failure. Checkpoint inspection remains available to the authorized operator. No successful receipt claims copy completion while unsafe or unresolved files remain.

A crash during copy publication can leave a signed, unregistered file, including a zero-byte file if the first write never succeeds. On the next admitted operation the service authenticates its owned name, registers a deletion intent and removes the incomplete publication. A registered nonempty file truncated to zero still fails its recorded length and digest checks. Reappearance of a previously erased registered file likewise queues it for erasure before ordinary operations resume. Unknown unsigned files cause refusal rather than deletion.

Deletion uses directory-relative file descriptors. Journal and copy reads open with no-follow and nonblocking flags before checking regular-file metadata, so a substituted FIFO is refused without waiting for a writer. Symlink, hardlink, directory, owner, permission, size, byte-digest and file-identity violations leave the intent pending and prevent a completion claim. Caller-supplied traversal or absolute paths are not deletion targets. Tampering with the inventory itself invalidates the store authenticator before cleanup. The owner-only process/filesystem trust boundary still applies; these checks do not isolate a malicious administrator who holds the keys.

`erase_managed_copy` lets the authenticated operator explicitly retire a registered copy, including a copy already removed externally. `managed_copy_status` reports the registered inventory and whether its erasure intents are complete. Neither operation certifies another system's custody.

## Limits of the erasure claim

The guarantee covers removal of registered local files from the managed directory. It does not certify SSD remnants, filesystem snapshots, cloud copies, downloads or arbitrary earlier exports. The inherited raw `export` return value becomes an unmanaged copy when handed to its caller. Public receipts continue to state `external_copies_erased: false`.

There is no restore API. A managed backup is not an authorization to roll back the service. Public/private hosting, external identity and invitation delivery, secret custody and rotation, retention and recovery procedures for external systems, accessibility co-design and native assistive-technology qualification remain operational or human acceptance. The new portable controls do not close those requirements.

## Synthetic qualification

Run the qualification in a new local directory:

```sh
PYTHONPATH=src python scripts/qualify_human_collection_operations_v2.py \
  --output /tmp/pelican-collection-operations-qualification
```

The script creates generated images, fictional response text, random in-memory credentials and controlled-clock identities. It exercises expired invitation recovery, a persisted-anchor restart, expired grant rotation, unchanged withdrawal deadlines, base-class rejection, export/backup erasure and preservation of the other synthetic participant's rows. It makes no model or network calls. Retain only its sanitized `qualification.json` for public evidence; the generated store, private anchors and preparation material remain local test artifacts.

Focused tests additionally cover authenticated inventory and journal tampering, substituted file paths and FIFOs, concurrent copy creation and withdrawal, empty/partially published orphans, erased-file replay, actual child-process exits before and after unlink, recovery from only the prior independent checkpoint after the original deadline, live-instance rollback against its newer retained anchor, and refusal when a journal write precedes an interrupted SQLite commit. These are E2 engineering observations. A passing synthetic result grants no recruitment, participant collection, independent reproduction, scientific promotion or production authority.
