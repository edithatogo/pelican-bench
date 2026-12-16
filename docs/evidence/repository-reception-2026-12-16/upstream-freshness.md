# Bounded estate standards freshness review

**Result:** no newly received, unmet mandatory control was found that requires
expanding the current PelicanBench hardening package within the requested
archetype, community, FAIR, release-supply-chain and maintenance scope. There is
a substantive new agent-skill update standard, already received by PelicanBench
in PR255, plus separately gated phase/track and issue automation that could be
considered in T20. Neither automation path is commissioned by this review.

## Fixed observation and comparison

On 16 December 2026 at **01:43:20.231 UTC / 11:43:20.231 Australia/Brisbane**, the
GitHub connector returned repository-standards main at
[`4ffa433445e516337dde35f7041d6352905baa36`](https://github.com/edithatogo/repository-standards/commit/4ffa433445e516337dde35f7041d6352905baa36),
tree `4f4dced1836f686f35b625f40f7ae8d10d95e030`. Main was read once; subsequent
file reads used that immutable commit. Later main changes were not chased.

| Comparison | Connector result |
| --- | --- |
| Documented estate baseline `157e069251cab0eeb1aa1a894bcc8e5d40ecfe9e` to the snapshot | Ahead 19 commits, behind 0; 133 changed paths. |
| Rechecked F05 baseline `a3c1b1e4dda6a6072a157729b3207c861e4be52a` to the snapshot | Ahead 3 commits, behind 0; 67 changed paths. |

Both comparisons report the base as their merge base and no oversized-comparison
flag. Their complete connector structured results are retained in
`compare-baseline.json` and `compare-f05.json`. File reads and local source
bindings are indexed in `audit-receipt.json`.

The inspected PelicanBench checkout is commit
[`5f6a55da18079e5de4c63611d520b7f09460ddb8`](https://github.com/edithatogo/pelican-bench/commit/5f6a55da18079e5de4c63611d520b7f09460ddb8),
tree `79acf083d9e3e7014de5fc4460ca218e0e9893d9`. Its working tree was clean
when read. This review does not assert completion of the current hosted
campaigns or protected reception.

## Existing policy contracts are unchanged

These six files were fetched at both the documented baseline and the fixed
snapshot. Each returned identical content and the same Git blob identity.

| Contract at the fixed snapshot | Unchanged Git blob |
| --- | --- |
| [Archetype profiles](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/profiles/archetype-profiles.json) | `cc7fd616e18f7379e444e0d83cd97f7bc8e25e96` |
| [Agentic solo-maintainer profile](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/profiles/agentic-solo.json) | `9426357261165d5bf275188d0ae2f99782b43e56` |
| [Community/bootstrap standard](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/docs/community-bootstrap-standard.md) | `0e32766dec1733df6bd6a122d998bdbbf593ef82` |
| [FAIR research software standard](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/docs/fair-research-software-standard.md) | `656447ff3409fbb77baf45cd144d089b92bdbdbc` |
| [Release supply-chain standard](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/docs/release-supply-chain-standard.md) | `06cc14f08089288ba20474222cb53416717a3f85` |
| [Product metadata standard](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/docs/repository-product-metadata-standard.md) | `e7c885601eec95c862ab6fb25cd4aeafbeb09ca0` |

The F05 document was also fetched at `a3c1b1e4` and has the same content/blob.
Its existing published-artifact, fresh vulnerability evidence, provenance,
rebuild and rollback acceptance requirements therefore remain the relevant
contract. Central canary implementation changes between the older baseline and
the F05 recheck do not supply PelicanBench's missing release evidence.

## Relevant received additions and applicability

| Received addition | Actual control and operating boundary | PelicanBench disposition |
| --- | --- | --- |
| [Agent skill dependency standard](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/docs/agent-skill-dependencies.md) | Keep the source revision, lock and loaded files coherent; retain one updater, reconcile adaptations and obtain independent receiving review. Installation mechanisms retain their own owners. The central release-only Conductor updater applies to that central installation; APM and host plugins are separate installations. | **Already adopted.** The [received implementation record](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/conductor/tracks/skill_dependency_updates_20261216/plan.md#L51) explicitly records [PelicanBench PR255](https://github.com/edithatogo/pelican-bench/pull/255), merge `e91ad36bdd826c39e24335df245077fc0a9dbded`, the reviewed `6e8f9a860bcdd6a2c423473c12e745200688c633` source and six preserved local adapters. No new APM migration or global plugin refresh is required by this hardening. |
| [Conductor execution cycle](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/docs/conductor-cycle.md) | A configured controller can implement one phase or track, validate it, obtain a fresh read-only review and repair within durable limits. It returns a local candidate to the existing PR lane. Consumer opt-in, isolated persistent runner, private state, qualified runtime and receiving checks remain required. No consumer is enrolled by the source change. | **Applicable future T20 option.** Existing interactive implementation/review and receiving discipline already follow the relevant process principles. Adopting this controller would be a separate bounded integration with its own execution evidence, not an obligation to activate it while completing PR256. The `repository` skill mode can preserve local adaptations if later chosen. |
| [Issue lifecycle](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/docs/issue-lifecycle.md) | Observation, assessment, durable claim, bounded implementation/review, native receiving verification and closure are distinct. The committed [policy](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/profiles/issue-lifecycle.json) disables execution and closure; the [acceptance manifest](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/profiles/issue-lifecycle-acceptance.json) is empty. Native closure currently binds repository-standards, not PelicanBench. | **Applicable future T20 option, uncommissioned.** Any adoption needs PelicanBench's receiving contract, qualified runtime, private shared ledger and existing writer. Keep partial/umbrella/held issues open and bind closure to actual receiving evidence. A passing fixture or policy Boolean does not establish operating readiness. |
| [Updated agentic workflow](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/docs/agentic-development.md) and [Conductor workflow](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/conductor/workflow.md) | The additions link the new components, retain one package/path owner and require checks plus independent review of the exact candidate before hosted/receiving acceptance. Candidate readiness does not complete track metadata, dependent milestones or external gates. | **Retain current discipline.** This supports the existing conditional closeout proposal: keep all 28 metadata files and 112 phase states unchanged until their own acceptance conditions pass. It introduces no extra human approver or new writer. |

For a later automation integration, select one execution path for each package.
The [issue contract's integration boundary](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/docs/issue-lifecycle.md#L33)
explicitly rules out nesting its repair loop around the cycle or treating a
cycle candidate as an issue-worker pass. The receiving owner remains shared;
a local cycle lock is not a substitute for the issue coordinator.

The cycle's [qualification record](https://github.com/edithatogo/repository-standards/blob/4ffa433445e516337dde35f7041d6352905baa36/conductor/tracks/conductor_cycle_20261216/qualification.md#L79)
reports that its attempted real Codex runtime stopped before inference. It
retains actual-model and persistent consumer-runner/handoff gates. This audit
reads that source record; it does not independently execute or qualify that
runtime.

## Preserve independent installation ownership

The reviewed consumer files still declare:

- Maintenance tooling: `6b9674be130517fcad26ee6225bb2f9c1c6fe5af`, with
  `agent.mode = handoff_only`, at most two queued PRs and two repair iterations.
- Conductor source: `6e8f9a860bcdd6a2c423473c12e745200688c633`, with separate
  reviewed upstream and adapter hashes. The recorded independent review file
  has SHA-256 `817c3ae361dd29543525e4da08f878e2f534ecc3eb23de85670168293ad2ce9c`.
- Renovate remains the declared dependency owner. The already documented
  hosted Dependabot-security overlap remains a separate operational
  reconciliation; new central skill policy is not evidence that it disappeared.

These settings are bound to exact local file hashes in the receipt. A future
maintenance refresh must update the coupled source lock, reusable workflow and
checkout references through their existing receiving process. This freshness
review grants no reason to replace those pins with moving main, to downgrade
the adapted consumer to the central release, or to refresh a separately
installed marketplace/desktop plugin.

## Suggested minimal documentation follow-through

A later authorized documentation closeout can link this fixed snapshot and
record that the coherent skill-update controls were already received in PR255,
while cycle/issue automation remain separately gated T20 candidates. Retain the
existing original baseline and F05 citations for their historical observations.
Do not relabel old receipts or turn the source availability into a claim of
unattended operation.

No new repository patch is proposed by this audit. Existing FAIR owner/deposit,
release/scientific acceptance and the two active frozen-workflow hold decisions
retain their previously documented status. This review neither reopens their
scope nor resolves them.

## Evidence boundary

This was a read-only GitHub-connector and local-text review. No upstream
implementation was executed, no tests or scanner campaigns were run, and no
repository, workflow setting, issue, dependency pin or plugin was changed.
Only this small outside-Git audit and its evidence files were written. The
comparison is bounded to the captured snapshot and relevant standards, not a
new whole-estate rollout or a claim about subsequent main.
