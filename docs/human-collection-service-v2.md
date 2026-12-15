# Local human-study service V2

This separately versioned service implements consent transactions, scoped sessions,
staged assignment access, durable response locking and withdrawal. Its evidence is
**E2 from synthetic local exercises**. It has no participant-facing HTTP server,
recruitment integration or production authorization. The existing practice interface
still discards its in-memory responses and performs no collection. The governed V1
protocol, original application, frozen T14 materials and current protocol lock are
unchanged.

## Contract and architectural decision

`pelicanbench.human_collection_v2.HumanCollectionV2` consumes an existing prepared
study and an independently retained preparation-manifest hash. It verifies the exact
file inventory and hashes before opening a store. The consent document binds explicit
versioned text, session/idle/invitation lifetimes and the withdrawal window. Its
version must match the prepared plan. Changing the text, keys, study or schema cannot
silently reopen an existing store.

The implementation uses Python's SQLite library, without a new dependency. SQLite
transactions use `BEGIN IMMEDIATE`, full synchronous commits and foreign keys. A
single transaction validates consent, consumes an invitation and issues a session;
another validates ownership and stage order, writes a response and appends its audit
event. Failed transactions roll back all those changes. Identical response retries
return the original receipt; a different response cannot replace a locked stage.

The service reuses `CalibrationSession` and the existing response validator. It does
not define a second scoring or response contract. Operator exports are checked by
the existing prepared-study return validator. Responses retain only the allowed
assignment, artifact, panel, consent, salted rater pseudonym, stage, response and
receipt fields. Field allowlists do **not** establish that permitted recognition or
defect text lacks identifying information; these payloads remain private research
data requiring appropriate handling before any release.

Storage revision 3 binds each retained response to one unique authenticated audit
event. Every transaction verifies the event chain, the keyed commitment of the exact
stored record and the record's ownership columns before proceeding. It also verifies
a keyed checkpoint covering the complete application state: configuration,
participants, allocations, invitations, consents, sessions, withdrawal capabilities
and retry receipts, revocation tags, responses, events and the response sequence
counter. Only the checkpoint authenticator itself is excluded from its digest.

Recomputing a public calibration receipt cannot authenticate a substituted response;
deleting a row or editing session expiry also invalidates the checkpoint. Response
and event insertion share one deferred-constraint transaction. After a valid
operation, the transaction verifies the resulting record/event bindings and updates
the state checkpoint before committing. Failed operations roll back the entire
change. Earlier revisions were unreleased synthetic prototypes; old stores are
rejected rather than silently migrated.

## Authorization and disclosure

The operator capability is required to allocate assignments, inspect the audit
anchor or export responses. An operator supplies an opaque random UUID from a
separate identity/recruitment system; raw recruitment identifiers are never stored.
The rater pseudonym is a study-scoped HMAC under a separate secret key. Server keys,
operator tokens, invitation tokens and session/withdrawal tokens are not persisted
as plaintext in the response database.

An invitation is a random, expiring bearer capability. It allows retrieval of the
consent document but cannot retrieve assignments, media or prompts. Explicit
acceptance of the exact consent version and document hash consumes that invitation
once. The resulting session has both idle and absolute expiry. A separate withdrawal
capability survives rating-session expiry until the disclosed withdrawal deadline.
Clock regression fails closed at session and event boundaries.

An accepted capability proves possession, not human identity. A consent event records
the submitted acceptance transaction; it is not independent confirmation that a
person read, understood or freely accepted the terms. Secure invitation delivery,
identity verification, assistance and the scoped governance conditions are still
operator obligations before real collection.

Allocations reserve complete task-scoped slots. One rater cannot take two slots for
the same panel/task. The server releases only owned image aliases and the information
permitted at the current stage. All original and repeated blind answers for the same
rater/task must be durably locked before **any** prompt for that task is disclosed,
including when that rater has allocations in more than one panel. Repeat-stage and
linked pair prerequisites also apply. Future prompts and explicit repeat links are
never embedded in an earlier view for client-side hiding.

## Storage and withdrawal

The local directory is owner-only (`0700`), the SQLite database is owner-only (`0600`),
and symlinked or more permissive paths are rejected. The trusted boundary is the
service process and its filesystem owner. These controls do not isolate a malicious
administrator who controls that process, its keys and its storage. SQLite has a
128 MiB page limit; this version supports up to 2,000 prepared assignments and 512
active participants, with at most 64 task slots per enrollment and 16 KiB per
validated response. Larger studies require a separately qualified storage profile.

Response records cannot be updated. Ordinary database connections cannot delete
them through the application schema. Authenticated withdrawal is the explicit
exception: one transaction deletes the reporting participant's response, consent,
invitation, session and allocation payloads and revokes access. Other participants'
records are preserved. Withdrawal is accepted even after the rating session expires,
provided its own window remains open. An idempotent retry returns the same minimal
withdrawal receipt. A keyed revocation tag prevents re-enrolling the same external
reference after it has already seen study prompts.

The audit ledger is append-only and contains event type, server time, keyed payload
commitments and an authenticated chain. It contains no response text, recruitment
reference, rater pseudonym or bearer token. Minimal keyed revocation and withdrawal
retry metadata remain after deletion. These are deliberately distinct from the
erased research payloads and still belong in the private operational store.

SQLite `secure_delete` and delete-mode journaling remove deleted payloads from the
active database's freed records. This is not a guarantee about SSD remnants,
filesystem snapshots, backups or previously exported copies. Those copies need an
approved retention/erasure procedure. The service reports this limitation explicitly.
Operators must retain audit anchors independently to detect rollback to an older,
otherwise valid database; a chain alone cannot detect restoration of a valid prefix.
An anchor includes the keyed state identity as well as the event count and head.
Session activity can therefore change the anchored state without appending an event.
The comparison checks an exact snapshot; a mismatch can indicate legitimate activity
since that snapshot as well as restoration or tampering.

## Synthetic qualification

Run the standalone exercise in a new directory. It creates small original images,
generated identities and synthetic responses; it uses no real participants, models,
network service or external credentials.

```sh
PYTHONPATH=src python scripts/qualify_human_collection_v2.py \
  --output artifacts/human-collection-v2
```

The exercise verifies full prepared-return validation, reopening the durable store,
expired-session rejection, authenticated withdrawal and preservation of the other
synthetic rater's rows. Its generated secrets remain in process memory. They are not
saved for operating the demonstration database after the exercise.

The integration tests additionally interrupt an actual child process after a response
insert but before commit, then reopen and verify that no partial stage survived.
They race duplicate submissions and withdrawal against submission, test unauthorized
media and prompt access, reject malformed/contact fields, exercise expiry boundaries,
and verify append-only triggers and an independently retained rollback anchor.
Independent review found that the initial event audit did not bind retained response
bytes back to their keyed commitment. The reproduced trigger-drop/restore substitution
attack now fails at audit, export, view and submission boundaries; its initial failure
and corrected execution are retained separately. Original synthetic receipts are not
rewritten as evidence for the correction.
Further review reproduced response deletion with the trigger restored and extension
of an expired session through direct database edits. Both are now rejected by the
authenticated state checkpoint. A separate regression restores a valid earlier
database with the same event head and confirms that the retained state anchor detects
the rollback.

## Remaining production work

T07-P2-W04 remains partial. A receiving application must still integrate secure
identity/invitation delivery, credential recovery, approved participant information
and consent, accessible participant and withdrawal interfaces, HTTP/TLS/CSRF and rate
controls, private hosted storage and secret custody. Production operations must cover
expired invitation recovery, session renewal, access reviews, incident response,
backups, export tracking and erasure within the agreed window. Independent security,
accessibility and governance qualification are required before recruitment.

No change in benchmark scores, judge eligibility, empirical evidence level or study
authorization follows from these synthetic tests.
