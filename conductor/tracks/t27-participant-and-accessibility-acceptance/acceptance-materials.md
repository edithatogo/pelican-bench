# T27 participant and accessibility acceptance materials

**Prepared 20 December 2026; unassessed and unapproved for participant use.**
This packet adds no participant observations, native assistive-technology results,
consent authority, deployment approval or independent human review. Recruitment
and real collection remain closed. T27 remains P3 partial / E2; its
[inherited requirements](inherited-plan.md) and [acceptance plan](plan.md) apply
unchanged. Preparation basis: main `06713ef8a630492d5d27075365a7b7fec863acd3`.

## Reuse and scope

Use the existing [accessibility protocol](../../../docs/accessibility-protocol.md),
[human-evaluation protocol](../../../docs/human-evaluation-protocol.md) and
[preparation/return-validation workflow](../../../docs/human-calibration-preparation.md).
The existing [exchange generator](../../../src/pelicanbench/human_study_exchange.py)
produces `blinded/participant-information.template.md` and
`restricted/store-handoff.md`. Complete and review those version-bound materials;
this packet introduces no replacement consent document or consent mechanism.

The [recorded governance determination](../../../docs/participant-governance-determination-2026-08-23.yaml)
binds the original calibration protocol and its conditions. It does not authorize
a materially different accessibility study, co-design activity or collection
platform. The steward must establish the applicable determination and authority
for each proposed human activity before invitations or observation begin.

The [collection interface](../../../hf/human-calibration/collection-v2/index.html)
and [HTTP service](../../../docs/human-collection-http-v2.md) are synthetic local
exercises. The separate [practice interface](../../../hf/human-calibration/reference_v2.py)
provides text-supported practice, explicitly outside blind-recognition measurement.
Reuse their controls and the existing collection operations; do not copy response
storage, authentication, assignment, recovery or withdrawal into this packet.

Neutral study-image labels preserve blind recognition but do not convey image
content to someone unable to inspect the image. Do not claim equal task access
from a labelled control alone. Co-design any alternative representation or task,
prespecify its intended outcome and comparability limits, and obtain the required
determination before use. Never silently add semantic descriptions to blind images
or pool text-supported practice with blind-recognition ratings.

## Co-design procedure and blank record

The steward must name an accountable study lead, facilitator, accessibility
evaluator, privacy custodian and independent human reviewer. These appointments,
participant selection, compensation and accessible support arrangements are
**unfilled**. Agent review can assess this preparation; it cannot fill human roles
or certify their decisions.

1. Before contact, bind the proposed activity, tasks, outcomes, eligibility,
   recruitment method, participant information, consent version, support options,
   withdrawal window and approved private record location. Record the applicable
   governance decision and its exact scope. No entry means no invitation.
2. Under that approval, ask participants which interface barriers, input methods,
   support and communication formats matter to them. Do not infer needs from a
   disability category or require a diagnosis. Record only approved functional
   information needed for the design; sensitive accounts stay in private custody.
3. With approved fixtures, walk through information/consent, assignment, correction,
   recovery, stopping and withdrawal. Let participants propose task/control changes
   and alternative interaction methods. Use an approved conventional or assisted
   comparison only where it answers the stated question; mouse use is not the
   automatic reference condition.
4. Record task completion, correction success, edit locality, time, action burden,
   assistance required, confidence, perceived control, frustration and artifact
   ownership where the approved design calls for them. Preserve qualitative
   observations separately. Assistance does not automatically invalidate a run;
   prespecify how its type and extent affect each comparison.
5. Offer breaks and stop immediately at the participant's request, distress,
   unintended disclosure or an unusable consent/withdrawal route. Follow the
   approved support/incident route. Do not infer withdrawal from merely closing a
   page, or pressure someone to finish an inaccessible task.
6. Reconcile proposals into accepted, deferred or rejected changes with reasons,
   responsible owners and retest criteria. Obtain permitted participant feedback
   on the summary. Freeze the revised protocol and assess whether its changes
   require a new determination before the main study.

Copy this blank record only into the approved private study location:

| Field | Required entry; currently unfilled |
| --- | --- |
| Activity and authority | Activity ID, protocol/consent hashes, determination reference and approved scope |
| Custody | Private record reference, authorized roles, retention/withdrawal policy |
| Session | Date, interface commit/build, approved fixture IDs and chosen interaction mode |
| Access and support | Consented functional preferences, support offered/used and stopping choices |
| Observations | Task/outcome, observable barrier, participant account and uncertainty; distinguish these from facilitator inference |
| Design decision | Proposed change, disposition/reason, owner, evidence needed and protocol impact |
| Follow-through | Permitted participant feedback, unresolved barrier, retest and independent review references |

There are no completed records. Public engineering receipts must not contain
participant identifiers, quotations, diagnoses, recruitment details or recordings.

## Native assistive-technology evaluation

Select the required OS/browser/assistive-technology combinations from approved
co-design needs and the intended deployment before qualification. Record exact
versions and settings. Keyboard-only, screen-reader, speech/switch input, mobile
assistive technology, magnification and contrast/forced-colour modes are candidate
routes, not claims that every route is supported. An omitted relevant route needs
an explicit study-access decision; absence is not a pass.

An authorized evaluator first uses fictional inputs in the existing local exercise.
Repeat the applicable checks on the exact T26-qualified deployment before
recruitment. Human observations require their own approval; automated DOM checks
do not establish what a native screen reader announces or what a participant can
understand.

| Journey | Native procedure and observation required |
| --- | --- |
| Orientation and information | Navigate headings/landmarks; read the information and privacy limits in order; locate help and stopping options without seeing the screen or using a pointer where that route is selected. |
| Invitation and consent | Reach labelled controls by the chosen input method; confirm no acceptance is preselected; inspect errors, focus order and announcements; decline/leave without submitting. Check that information remains accessible before acceptance. |
| Recovery and withdrawal code | Find, read and copy the code and deadline; test the existing keyboard copy fallback. Record whether the instructions and deadline are usable. Follow only the approved credential-recovery procedure; do not add a new one. |
| Assignment and responses | Verify focus after each transition, labels/instructions, unselected defaults, usable numeric/select/text controls, neutral A/B image names, and response locking before prompt disclosure. Test every stage and stop on a blinding defect. |
| Errors and recovery | With the existing fictional failure fixture, verify that the error is perceived, stale answers cannot be submitted, and the reload control is reachable. A recovered assignment must start empty and retain the original disclosure boundary. |
| Reflow and perception | Test the selected small screen and actual browser zoom/text enlargement, including 200% and 400% where supported; inspect clipping, obscured focus, readable controls and images. Check selected light/dark, contrast and reduced-motion settings. Record unsupported settings explicitly. |
| Completion, leaving and withdrawal | Check status announcements, completion and leaving instructions; distinguish forgetting displayed codes from erasure. Use the saved code after reload and verify the precise stated erasure scope. Test expired/unavailable recovery using existing fixtures. |

Use this blank result form for each combination and journey:

| Field | Required entry; currently unfilled |
| --- | --- |
| Evaluation identity | Evaluator role/conflict declaration, date and protected record reference |
| Exact target | Source commit, application/runtime versions, deployment reference and fixture IDs |
| Native environment | Device, OS, browser, assistive technology, versions and relevant settings |
| Observation | Steps, expected behaviour, actual focus/announcement/output, assistance used and reproduction details |
| Outcome | `unassessed`, `pass`, `fail` or `not applicable` with explicit reason; never infer pass from an automated receipt |
| Remediation | Barrier severity for the intended journey, owner, fix revision, retest and unresolved limitations |

Record only sanitized technical summaries in the repository. Screenshots, audio,
screen-reader recordings and free-text accounts require approved private custody
and consent before capture. Passing a subset does not establish whole-site WCAG
conformance, native AT support for other combinations or human usability.

## Draft accessibility statement — not for publication

The responsible owner must replace every bracketed field, verify each assertion
against the exact deployment and approve the statement before recruitment.

> **Service:** [approved study title and deployment]. **Owner:** [accountable
> institution and role]. **Reviewed:** [date and exact version].
>
> This service is not currently open for research participation. Its local
> demonstration has labelled controls and supports keyboard operation, responsive
> layout and reduced-motion styles. Approved test results for the service are
> [tested combinations, evidence and date; currently unassessed].
>
> Study images use neutral labels during blind recognition. These labels do not
> describe the image content. [Approved alternative tasks/support and their
> limitations; currently unresolved.] Text-supported practice does not measure
> blind recognition. Known barriers and unsupported combinations are [reviewed
> list; currently unassessed]. No complete accessibility or usability claim is made.
>
> For an accessible format, assistance, a barrier report or a complaint, use
> [approved contact/method, response arrangement and escalation owner]. Participation,
> stopping and withdrawal follow [approved information and consent version].
> Forgetting this page's codes does not erase saved responses. The approved
> withdrawal deadline and scope are [verified service-specific details].

This draft is incomplete and cannot serve as the deployment statement. It creates
no support commitment, contact route, publication permission or recruitment authority.

## Privacy, custody and operational decisions

Reuse the [collection core](../../../docs/human-collection-service-v2.md),
[operations profile](../../../docs/human-collection-operations-v2.md) and canonical
return validator. Integrity receipts establish byte/assignment consistency, not
human origin, comprehension or valid consent. The privacy custodian and T26 owner
must complete these decisions before any actual record is collected:

| Data/control | Required decision and evidence; currently unresolved |
| --- | --- |
| Recruitment and identity | Approved private identity/contact location, access roles and secure invitation/recovery delivery. Keep the identity-to-pseudonym linkage outside released research tables. |
| Consent and authority | Exact approved information/document hash, applicable determination, recorded acceptance, re-consent/change rule and auditable custody. Reuse the generated template and existing service. |
| Ratings and support information | Approved fields and purposes; bounded recognition/defect text can still identify a person. Define private review/redaction and access handling without silently overwriting original observations. Do not add diagnostic or access-needs fields to the rating schema. |
| Retention and withdrawal | Exact retention periods, withdrawal deadline, time basis, participant instructions and deletion responsibilities for each record class; no default periods are supplied here. |
| Copies and backups | Inventory active stores, exports, backups and analysis copies; assign custodians and demonstrate erasure/reconciliation. Local managed-copy deletion does not certify cloud copies, downloads, storage remnants or unrelated exports. |
| Incident and support | Named support/privacy owner, approved contact/escalation route, stopping/containment procedure and authority to restart. Retain only needed private incident information. |
| Public evidence | Publish only separately authorized, sanitized technical/aggregate evidence. Keep responses, identity links, grants, recordings and sensitive accounts off public runners and repository artifacts. |

The HTTP demonstration's saved-code route and the operations profile's
operator-controlled recovery have different qualified boundaries. T26 must
demonstrate the selected production integration, identity checks, secure delivery
and unchanged consent/response/withdrawal constraints. This packet neither joins
those components nor certifies a production recovery path.

## Independent human-study review form

Before recruitment, a suitably qualified independent human reviewer must assess
the proposed study and return a version-bound decision. After approved execution,
review actual evidence and limitations separately. A software agent's independent
code review is useful engineering evidence and is not this human-study review.

| Field | Required entry; currently unfilled |
| --- | --- |
| Reviewer | Name/role in approved custody, competence, independence and conflicts |
| Bound packet | Protocol, sample/allocation, consent, accessibility, privacy, runtime/store and analysis revisions/hashes |
| Design review | Intended inference; co-design influence; accessible comparisons; sampling/precision rationale; burdens, support, stopping rules and exclusions fixed before outcomes |
| Scientific controls | Blinding, immutable originals, repeats, rater/task/panel effects, missingness, uncertainty, held-out use and accommodation comparability |
| Operational review | Governance scope, T26 production evidence, actual AT results, accessibility statement, custody, withdrawal and incident ownership |
| Findings | Finding ID, evidence, consequence, responsible owner, required fix and independently verified disposition |
| Decision | Approve the exact stated scope, require revision, defer or reject; date, authority, conditions and retained receipt. No default approval. |
| Post-study review | Actual recruitment/consent evidence, deviations, exclusions, adverse events, observations and analysis; distinguish human evidence from all synthetic/advisory results |

## Acceptance handoff and open gates

All rows remain open. The benchmark steward (`edithatogo`, current issue assignee)
is accountable for appointing the unfilled human and operational roles; assigning
a role in this table does not assert that a person has accepted it.

| Gate / owner | Exact evidence and next action |
| --- | --- |
| Co-design — T27 [#242](https://github.com/edithatogo/pelican-bench/issues/242), steward/study lead | Establish applicable authority and approved materials; commission actual co-design; retain privately held observations, participant-informed decisions and independent review. |
| Native AT and statement — T27 accessibility evaluator/owner | Select relevant combinations; execute the journeys on the exact intended service; fix/retest barriers; approve the completed accessibility statement before recruitment. |
| Production — T26 [#236](https://github.com/edithatogo/pelican-bench/issues/236), operational and privacy owners | Qualify the hardened app, private response store, identity/delivery, runtime, recovery, consent/withdrawal, copies, secret custody and operational responsibilities. Supply exact deployment/evidence references; a loopback or CI pass is insufficient. |
| Calibration — T07 [#53](https://github.com/edithatogo/pelican-bench/issues/53), analysis lead | Supply the frozen study/allocation/analysis handoff; admit only approved actual returns via the existing validator; report reliability, uncertainty, exclusions, rater/task effects and support-related comparability. |
| Repair ratings — T14 steward/analysis lead | Preserve the [D044 packet](../../../docs/t14-human-calibration-decision-packet.md) and exact frozen allocation. Obtain its separate exact-hash rating authorization before ratings; return analysis to T14 without changing its sample, thresholds or independent-evidence claims. |
| Human study and independent review — steward/study lead/reviewer | Complete the applicable preceding gates, approve recruitment for the exact scope, conduct the governed study, retain observed outcomes and independent human review. A sole rater cannot establish inter-rater agreement or independent human validation. |
| Stable P3 — T27 with existing operations/release owners | Retain the original performance, fuzzing, security and supply-chain budgets; bridge/migration/deprecation policy; incident/archival ownership; and stable-release checkpoint. Obtain the required exact-source execution/operational receipts, not a replacement checklist. |
| Integration — designated integrator | Review the focused change and actual full-harness/protected-check receipts. Merge, receiving-main qualification and any eventual archival remain separate decisions. |

This preparation performs no outreach, collection, new credential/permission
setup, deployment or publication. It changes no protocol, sample, score,
historical receipt or evidence level. Each completed future review must retain
its actual source and scope; filling a template is not acceptance.
