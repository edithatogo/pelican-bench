# T26 operational acceptance packet

## Scope and current decision

This packet reconciles remote main `06713ef8a630492d5d27075365a7b7fec863acd3`
on 20 December 2026. T26 remains **P2 partial, P3 planned, E2**. Package
T26-P2-W02 (#234) remains partial at E2; T26-P3-W01 (#236) remains blocked
at E0. None of the inherited acceptance criteria is waived.

The current connector [readback](evidence/2026-12-20-hosted-readback.json)
confirms the development dataset and static explorer revisions. It establishes
no live OpenEnv or participant-service acceptance. The known OpenEnv target
returned `not_found`; this means absent or not visible to the connected account.
No production participant endpoint or private response dataset identifier is
configured in the inspected publisher and collection contracts.

The connected personal account reports no PRO entitlement. The
[provider's current policy](https://huggingface.co/docs/hub/spaces-overview)
requires PRO to create a personal Docker Space, even when CPU Basic has no
hourly compute charge. Selecting a new plan, account, deployment, credential,
resource or publication is outside this session's authority. An existing
eligible target must be identified and explicitly approved before live work.

## Received implementation and ownership

Reuse the existing [OpenEnv source and container](../../../hf/openenv/README.md),
[participant HTTP adapter](../../../docs/human-collection-http-v2.md),
[collection core](../../../docs/human-collection-service-v2.md) and
[operations profile](../../../docs/human-collection-operations-v2.md).
The received T07 operations code already provides invitation/grant recovery,
managed exports and SQLite snapshots, journal-bound reopening, and erasure of
registered local copies. Its current source hashes match the retained
[T07 qualification](../../../benchmark/evidence/t00-t20-finalization-2026-12-15/t07-operations-qualification.json).
That historical receipt is not a new T26 execution or independent reproduction.

The new [integration check](../../../tests/integration/test_t26_operational_http_v2.py)
connects these existing components at the ASGI request boundary. It uses generated
images, fictional responses and temporary synthetic capabilities only. An ASGI
exchange is not a listening socket, TLS endpoint, container or participant study.
The separate existing HTTP qualifier exercises an actual loopback socket.

| Track | Responsibility at this handoff |
| --- | --- |
| T26 | Hosting eligibility, actual endpoint and TLS, private store, operational identity/delivery, custody, incident and recovery acceptance. |
| T27 / #244 | Participant information, interface accessibility, co-design, native assistive technology and recruitment readiness. The existing UI assets remain unchanged. |
| T07 / #53 | Assignment/response contracts, validated blinded exports and empirical judge/rater/task analysis. Synthetic fixtures do not supply calibration evidence. |
| T20 / #135 | Shared stable-release, migration and maintenance acceptance. T26 consumes its evidence without duplicating the active maintenance work. |

## Repeat the authorized local qualification

Use a fresh checkout, the pinned Conductor submodule and the existing locks.
Choose new output directories; keep generated stores, prepared study material,
capabilities and anchors private. Publish only inspected, sanitized receipts.

```sh
git submodule update --init --recursive
uv sync --locked --extra dev --python 3.14
uv run --locked --extra dev python -m pytest -q \
  tests/integration/test_t26_operational_http_v2.py \
  tests/integration/test_human_collection_operations_v2.py \
  tests/integration/test_human_collection_http_v2.py \
  tests/integration/test_human_collection_v2.py
uv run --locked --extra dev python scripts/qualify_human_collection_operations_v2.py \
  --output /tmp/pelican-t26-operations
uv sync --locked --project hf/human-calibration/reference-v2-runtime --python 3.14
hf/human-calibration/reference-v2-runtime/.venv/bin/python \
  scripts/qualify_human_collection_http_v2.py \
  --output /tmp/pelican-t26-http --enable-synthetic-loopback
uv run --locked --extra dev bash scripts/harness.sh
```

The unchanged [OpenEnv exporter](../../../hf/openenv/build_deployment.py)
prepares an unpublished source bundle from a **clean committed** checkout:

```sh
python hf/openenv/build_deployment.py --output /tmp/pelican-t26-openenv-source
```

The [existing optional workflow](../../../.github/workflows/openenv-transport.yml)
owns exact-closure auditing, official-client replay and isolated container
execution. The earlier [container receipt](../../../benchmark/evidence/track-completion-2026-12-15/t11-openenv-hosted-9d68ddf-receipt.json)
remains historical CI evidence. A source export is not an image execution or a
live deployment. The current loopback-only participant adapter has no production
mode or remote-store configuration; the OpenEnv image does not supply those.

## Unmet acceptance gates and accountable next actions

The repository does not identify appointed production operators or custodians.
Dylan Mordaunt, as project steward, must name the accountable people below and
record decisions before they can supply operational evidence. Role names here
are required assignments, not invented appointments or approvals.

| Gate | Responsible owner / decision | Evidence needed before acceptance |
| --- | --- | --- |
| Eligible hosting and exact targets | Steward and hosting account owner | Existing approved compute Space/account and resource limit; exact OpenEnv and participant URLs and private response-store ID; authority for each action. Non-PRO metadata and an unseen target do not establish this. |
| Deployed source and endpoint | Named service operator | Immutable source/image and dependency receipts; actual endpoint readback and official-client session/expiry replay against that revision. Keep failures and distinguish public explorer from execution/collection. |
| TLS and deployment boundary | Service operator | Actual certificate/hostname validation, renewal ownership, approved ingress/session configuration and deployed behavior. The loopback adapter rejects proxy authority and has no production mode; do not expose it by merely changing the bind address. |
| Identity and credential delivery | Service operator with T27 owner | Approved identity verification, invitation and recovered-capability delivery, custody/rotation and revocation procedures. Prove a recovered grant preserves consent and withdrawal deadlines. Raw secrets and participant identifiers stay out of public receipts. |
| Private response store | Data custodian and service operator | Actual access/visibility readback and an approved test of authorized append, immutable response handling and unauthorized denial, persistent storage after restart, retention and access review. No participant data may enter public runners. |
| Consent, export and withdrawal | T27 participant/governance owner with T26 operator | Actual approved consent/version binding and comprehension/accessibility evidence; protocol-bound blinded export; withdrawal window, revocation and erasure behavior on the approved service. T07 receives only admitted validated exports. |
| Backup and disaster recovery | Data custodian, operator and independent witness | Named backup and independent-anchor custodians; retention, recovery point/time objectives; an approved restore/reconciliation procedure; witnessed recovery from an actual matching backup and proof of completeness. Local reopening is not restoration. |
| Copies and erasure | Data custodian | Inventory and verified erasure/retention decisions for managed files, downloaded exports, off-host backups, object versions and infrastructure snapshots; failure and retry receipts. Local unlink does not prove external or physical-remnant erasure. |
| Operations and stable release | Service owner and designated integrator, with T20 | Monitoring and capacity evidence for the intended workload, incident contacts, maintenance/deprecation plan, rollback/recovery and archival sign-off; actual required CI/receiving checks for the accepted revision and original stable-release criteria. |

The private-store acceptance criterion is append-only for accepted responses;
it does not remove the separately required consent withdrawal and erasure
obligations. The custodian must reconcile these in the actual retention policy.

## Incident and recovery boundary

Before admitting traffic, the operator must record independent checkpoint custody
and monitor the documented copy/journal limits. The current profile permits
32 present managed copies, 512 lifetime copy records, 128 MiB per copy, 256 MiB
active/pending copies and 8,192 journal records. These are local limits, not
measured production capacity or a retention policy.

If the database and journal disagree, stop admission and preserve the private
evidence for the accountable operator. Do not reset/truncate the journal, adopt
an arbitrary anchor, fall back to the base class or overwrite the active store
with a snapshot. The received implementation deliberately has **no restore API**.
Restart/reopening and capability recovery are separate from disaster restoration.

For pending managed erasure, use the existing reconciliation and checkpoint
interfaces, retain failures, and report completion only after every relevant
registered copy has been removed. External copies require their custodians'
receipts. On a deployment incident, stop collection, retain the last trusted
source and checkpoint, escalate to the named service/data owners, and resume
only after the approved recovery and withdrawal obligations are verified.

The temporary JSON compatibility runtime must be reviewed before its documented
31 May 2027 maintenance deadline. No gate in this packet promotes a scientific
claim, permits recruitment or certifies production, TLS, backup restoration,
external erasure, human accessibility or E3/E4/E5 evidence.
