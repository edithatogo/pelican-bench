# Bootstrap advisory remediation — 16 December 2026

The dependency review for [PR #256](https://github.com/edithatogo/pelican-bench/pull/256)
identified two existing vulnerabilities when uv became an explicit, hash-locked
tool dependency. The first candidate used uv 0.11.8. Its successful integrity
checks and earlier test runs remain historical observations; they do not clear
these advisories.

## Findings and bounded correction

| Advisory | Affected uv versions | Fixed version | Observed severity |
| --- | --- | --- | --- |
| [GHSA-hq85-5cpj-mr62](https://github.com/astral-sh/uv/security/advisories/GHSA-hq85-5cpj-mr62): affected bundled emSign CA trust | Below 0.13.4 | 0.13.4 | GitHub's reviewed advisory database and dependency gate: Critical; upstream maintainer: High. |
| [GHSA-4gg8-gxpx-9rph](https://github.com/astral-sh/uv/security/advisories/GHSA-4gg8-gxpx-9rph): generated entry points can write outside the intended scripts directory | Below 0.11.15 | 0.11.15 | Moderate; the maintainer states that upgrading is the only workaround. |

The receiving candidate uses the official **uv 0.13.15** release. Its
[bootstrap requirements](../tooling/uv-bootstrap-requirements.txt) allow only the
18 published wheel hashes; installation still requires hashes, binary wheels,
no dependency resolution and forced reinstallation. This upgrades the installer
used by 22 commands across 16 unfrozen workflows and the local bootstrap.

Both resolver container stages use the independently retrieved Linux/amd64
manifest `sha256:ab9d52c317b0d865ba3b5a267641157938b68aa057ac775dc952d40bd3ecd9d5`.
The OpenEnv deployment preparer requires the same tool version and metadata.
The initial remediation preserved all three project locks and declarations.
Its offline exports with the patched tool retained the exact requirement, marker
and hash sets: 28 core records, 110 optional OpenEnv records and 69 reference-runtime
records. These are lock/export comparisons, not claims that every optional
runtime has executed.

The first dependency-review failure is retained at
[run 49682976005](https://github.com/edithatogo/pelican-bench/actions/runs/49682976005).
No advisory exception, severity threshold reduction or dependency gate bypass
is introduced. Final-source dependency review, native harness and container
execution must qualify the replacement; earlier uv 0.11.8 runs cannot do so.

## Two active frozen installers remain unresolved

These files are among the 61 exact inputs of `PB-PROTOCOL-2026.08-r10`:

| Workflow | GitHub identity | State observed on 16 December 2026 |
| --- | --- | --- |
| [Local CPU SVG canary](https://github.com/edithatogo/pelican-bench/actions/workflows/local-cpu-canary.yml) | 454574318; `.github/workflows/local-cpu-canary.yml` | Active; installs and executes uv 0.11.8. |
| [SVG model qualification](https://github.com/edithatogo/pelican-bench/actions/workflows/model-qualification.yml) | 454480148; `.github/workflows/model-qualification.yml` | Active; installs and executes uv 0.11.8. |

Their bytes and the current study lock remain unchanged. A freeze establishes
provenance, not a security exemption. Both installers execute before the later
Python readiness/authorization guards. Read-only repository permissions, absent
provider credentials and a blocked scientific gate therefore do not eliminate
the bootstrap exposure.

An administrative hold was proposed but **was not applied**: automatic approval
review required explicit authority to stop these named qualification workflows.
No alternate disabling route or indirect runtime guard was used. Their active
state is a remaining security issue; the repository must not claim that every
executable uv pin has been remediated.

The concrete pending decision is to disable these two workflow IDs until the
receiving procedure is governed and qualified. That change would prevent new
triggers and reruns without deleting the protocol-bound files. It would not
cancel existing runs, which require separate inspection and disposition.
Neither workflow is one of the eight required main-branch checks. Any authorized
hold needs fresh before/after API evidence and a current run inventory.

## Governed restoration proposal

The existing [amendment 009](v1-pilot-amendment-009.md) provides a precedent for a
security correction with a distinct receiving execution identity. A bootstrap
amendment should preserve the exact r10 lock and historical workflow bytes,
record outcome-exposure timing and compatibility, and bind the corrected
procedures to a new revision and lock. Tasks, models, prompts, scorers, budgets,
authorization and scientific acceptance remain unchanged.

A separately named safe workflow could support engineering preparation, but it
would not disable the old workflows or establish that the r10 procedure had
executed. New qualification evidence must identify the actual workflow, source,
tool and receiving protocol; historical evidence must never be relabelled.
This proposal does not apply an amendment or authorize new model execution.

## Evidence boundaries

Author and independent-review receipts identify fresh official metadata, wheel
installation, container manifests, unchanged locks and focused tests. The
patched installer passed 14 focused contract tests, including the existing
tamper controls and cross-file version/image consistency. Actual OpenEnv
deployment preparation produced 28 files; a synthetic old-version banner was
rejected before export without executing the vulnerable tool.

The related CA-scope inspection found certifi 2026.11.20 in all three active
Python locks, later than the upstream emSign-removal fix. Cargo's lock contains
no webpki, rustls, openssl or native-tls package. This bounded inventory does not
assess unrelated system trust stores. The root and OpenEnv project audits cover
their own closures; a passing project audit alone does not qualify a separately
installed bootstrap executable. The reference runtime retains its documented
manual audit procedure.

Source-bound local qualification and final protected/receiving execution are
recorded separately. Earlier bootstrap, fuzz, mutation and full-harness receipts
retain their actual tool versions, failures and source identities. This work
does not advance E2, complete sustained-operation acceptance, or authorize a
release, deposit or scientific promotion.

## Receiving the concurrent versioning implementation

PR #257 merged at `b30a18dc31a05bee28e71a00d177d3c384683f66` while this
remediation was being qualified. Its version-authority migration changes the
three editable-project locks and declarations. This integration preserves those
received bytes and the new logging/statistical work; it does not restore the
older project metadata to reuse an earlier pass. Combined-source exports,
installed-package versions, container behavior and exact-source fuzz replay
require fresh qualification. The earlier 28/110/69 export comparison and
pre-reconciliation harness receipts remain historical observations.

The GitHub review also exposed a host-test UID assumption. The repaired host
helper keeps the adapter assertions but emits no container receipt; the actual
entry point rejects root before behavior even under Python optimization.
Author and independent 16-test suites, a real no-op edit mutant and an isolated
deleted-guard control are retained in the separate UID-repair evidence. UID0
policy controls were simulated on a UID1000 host; actual container execution
remains a hosted requirement.

## Protected reception of the bounded correction

[PR #256](https://github.com/edithatogo/pelican-bench/pull/256) was received
at 504e64aa5ed33f6ac7c2e138beef5bf8112ebd5c. Its tree exactly matches the
reviewed PR tree. The [receiving record](repository-reception-2026-12-16.md)
binds the patched installer, actual container/version/clone checks, full
native PR campaign and subsequent default-branch observations separately.
Earlier candidate receipts and the original advisory failure are unchanged.
This reception does not resolve the two frozen workflow holds or authorize
a protocol renewal, release, deposit or scientific promotion.
