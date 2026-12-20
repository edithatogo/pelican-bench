# T23 acceptance preparation protocol

**Protocol ID:** `t23-ontology-acceptance-preparation-v1`

**State:** preparation design locked; actual study freeze pending

**Collection authorized:** `false`

**Evidence boundary:** E2 engineering preparation; T23 P3 remains partial

The [acceptance lock](acceptance-lock.json) stores SHA-256 hashes of the bound
protocol, code and source files. A changed input requires a reviewed replacement
lock and protocol revision. A successful preparation run supplies no expert
approval, human annotations, registration or independent operational acceptance.

## Ownership and decisions

Dylan Mordaunt / `edithatogo` is the benchmark steward and namespace owner.
The steward must appoint eligible human experts, the study owner, a statistical
reviewer and an independent operational reviewer. No appointment or approval is
inferred from this packet. Reviewer qualifications, conflicts, signatures,
decisions and dates remain blank until supplied by their actual owners.

| Decision | Responsible owner | Evidence required |
| --- | --- | --- |
| Feature tiers and interpretation | Domain experts and steward | Source-bound independent reviews and disagreement dispositions |
| Collection and final freeze | Study owner and steward | Approved addendum, corpus, wording, consent and sampling decision |
| Collection contract/operations | T26/T27 receiving owners | Qualified return contract, stage locking, storage and accessibility |
| Analysis and reproduction | Statistical and independent reviewers | Prespecified estimands, qualified analysis and reproduced results |
| Namespace and recovery | Namespace owner and independent operator | Approved target/policy, registration and operational receipts |

## Reproduce the preparation

Use the documented locked environment and initialized Conductor submodule. From
the repository root, choose a fresh output directory:

```bash
PYTHONPATH=src python scripts/prepare_ontology_acceptance.py \
  --output artifacts/t23-acceptance
PYTHONPATH=src python scripts/validate_ontology_shacl.py
bash scripts/harness.sh
```

Preparation requires current source bytes to match the lock. Its manifest binds
the protocol, inputs and generated files. Retain command output, exit status,
revision and environment with each actual receipt. An unavailable genuine SHACL
engine is blocked. Fixture passes do not establish the harness or receiving checks.

## Generated packet

Ready-to-use blank worksheets are retained in [review-templates](review-templates/).
The regression check compares their bytes with a fresh preparation. Keep these
owner materials separate from blinded participant presentations: they expose
expected ontology tiers and question context. The manifest's `baseline_revision`
identifies inherited inputs; the execution receipt identifies the producing revision.

| File | Meaning |
| --- | --- |
| [expert-review.csv](review-templates/expert-review.csv) | Effective concept tiers, term-only concepts and relation requirements; human decisions blank |
| [question-review.csv](review-templates/question-review.csv) | Original unedited natural-language questions and compatibility-case references; decisions blank |
| [annotation-template.csv](review-templates/annotation-template.csv) | Header-only proposed worksheet; not an accepted production return payload |
| [analysis-template.json](review-templates/analysis-template.json) | Reporting template with empirical estimates `null` |
| `competency-check.json` | Actual deterministic compatibility results with their limited scope |
| Namespace preparation outputs | Existing owner submission preparation, retaining unresolved target and approval gates |

These are preparation materials. Do not fill human fields with agent judgments,
copy fixture responses into empirical tables or interpret null estimates as zeroes.

## Expert review

Review each source separately by path, hash, ontology ID and version. Use
`Ontology.required_feature_profile()` for effective concept tiers, including
inherited defaults and explicit overrides. Include concepts without features and
relation requirements so coverage extends beyond explicit tier declarations.

Review all six existing tiers: necessary, diagnostic, common, optional,
style-dependent and prohibited. Record absent examples as missing coverage.
Generic and specialised ontologies can assign different tiers to the same feature;
preserve both source identities for expert assessment. Do not merge by bare ID.

An anatomy/taxonomy expert reviews animal identity and meaning; a mechanics/interface
expert reviews object structure, roles and interactions. Annotation-method and
accessibility review assesses consistent human interpretation. Record expertise
and scope rather than treating one reviewer as qualified for every domain.

Retain each independent first decision, rationale, supporting reference, ambiguity
or visibility concern, and proposed disposition. Reviewers record disagreement
before consensus. Consensus and steward decisions never overwrite individual reviews.

Passing competency cases establishes logical compatibility only, not natural-language
clarity, biological validity or human interpretability. Wording or tier proposals
remain separate candidates subject to governed review and the
[release policy](../../../docs/release-policy.md).

## Human annotation preparation

Reuse the [human protocol](../../../docs/human-evaluation-protocol.md),
[preparation guide](../../../docs/human-calibration-preparation.md) and existing
T26/T27 interfaces. This packet creates no collection service and does not expand
the scope of the existing governance determination.

Before recruitment or annotation, the study owner must approve and freeze:

- Actual rights-admitted corpus and immutable artifact/render bindings.
- Exact questions, ontology versions, answer categories and visibility rules.
- Intended inference, panel eligibility, allocation and independent rater counts.
- Sampling strata/seed, sample-size/precision rationale and stopping criteria.
- Consent version, governance scope, approved store and access rules.
- Qualified collection contract, analysis plan and independent review arrangements.

The existing 96-artifact target is a planning input, not proof of adequate precision
for each question, panel or tier. Material changes require governance scope review.

### Blinding and response locking

Collect blind open recognition before revealing the prompt or derived questions.
Hide model identity, source code, automatic scores, expected answers, expert
consensus and other responses. All same-task original and repeat blind responses
must lock before disclosure, as required by the existing return validator.

After locking, present the approved question and permitted context. Collect
independent first-pass ratings before discussion. Keep repeats separately identifiable
in restricted analysis data; they are not additional independent raters.

Distinguish absent, unobservable, inapplicable and missing observations using the
approved dictionary. Occlusion is not automatic absence. Record withdrawals and
exclusions with prespecified reasons. Adjudication is a separate versioned layer.

### Atomic-question contract gate

The existing staged contract accepts recognition text/confidence, criterion
ratings/defects and pairwise preference; arbitrary atomic-question fields are
unsupported. The header-only worksheet is an addendum proposal for owner review,
not a compatible production payload. T26/T27 owners must qualify the approved
addendum, stage restrictions, source bindings, privacy and return validation before
collection. Do not repurpose pairwise votes as feature labels or silently extend stages.

Participant linkage, salts, consent records and identifiable free text remain in
the approved restricted store. Public preparation contains blank worksheets and
approved aggregate evidence. Integrity checks do not prove human origin or consent.

## Prespecified analysis and reporting

The statistical reviewer finalizes analysis before seeing outcomes. Bind the final
protocol, inputs, exclusions, estimator, uncertainty method and reproduction
environment in the actual study freeze. Unsupported estimates remain null with reasons.

Report eligible, selected, returned, valid and excluded artifacts, questions and
distinct raters. Tabulate completeness, categories and disagreement by panel,
question, tier, ontology version and interface. Preserve denominators and missingness.

Use distinct-rater first-pass observations for inter-annotator agreement. Analyse
repeats separately for within-rater consistency. Keep panels separate unless the
prespecified model justifies pooling. Report original and adjudicated results
separately, with uncertainty and the scope of generalisation.

Existing staged analysis is descriptive support: artifact-level grouping does not
separate panels or remove repeated raters. Its nominal-alpha calculation requires
independent qualification for unequal rater counts before being described as standard
Krippendorff alpha. Do not manufacture binary labels from recognition text or ratings.

Reuse validation/analysis interfaces only where inputs match. Atomic-question
agreement, uncertainty and any hierarchical model require qualified analysis for
the final design. An independent analyst must reproduce accepted results from the
frozen authorized evidence. Engineering examples cannot supply empirical estimates.

## Namespace, licence and version acceptance

Reuse the [namespace packet](../../../docs/namespace-registration/README.md) and
[ontology runbook](../../../docs/ontology-operations-runbook.md). The configured
registration route remains `edithatogo/w3id.org`; the ontology document target is
unresolved. At upstream commit `f2d6f72e6bb47a936a5aee17bb826c30aad778f0`,
`ids/pelicanbench` was absent. The configured owner fork returned 404 to the connector:
it is unavailable to this connection and requires owner confirmation. These are
repository observations, not evidence of deletion or a live resolver probe.

Before registration, the owner approves the exact HTTPS document target, hosting
control, representations/term routes, licence and version policy. Verify document
bytes and mappings against admitted sources; record content types, redirects,
version selection and absent-term behaviour. Apply existing release policy without
changing normative terms. A project landing page does not establish term resolution.

Only the authorized owner may register or change resolver rules. Acceptance needs
actual registration evidence and independent read-only checks of root, ontology,
term and version routes against the approved target. Templates and local route
simulations cannot close this gate.

## Incident, recovery and final acceptance

The operator acknowledges ownership and an escalation route. Use the existing
runbook to stop affected exports after invalid/conflicting input, retain diagnostics
and recover supported versioned bytes. Preserve historical outputs; changed
interpretations require versioned corrections.

Prepare a bounded recovery exercise with the authorized operator. Retain scenario,
source/target versions, actions, checks, elapsed times, failures and independent
review. A procedure or agent-only rehearsal is preparation, not operational acceptance.

T23 remains open until attributable expert reviews, actual authorized annotations,
qualified independently reproduced analysis, approved registration/resolver checks
and independent operational acceptance are retained. The actual revision must pass
the harness and receiving checks. Integrating this packet does not promote T23
beyond E2, close P3, authorize publication or alter normative ontology terms.
