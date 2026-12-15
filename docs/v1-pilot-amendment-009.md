# V1 protocol amendment 009: artifact transport hardening

Recorded 15 December 2026 after hosted review of PR #211, starting at
`53efee37b0d33df01c1c3d449c1e0a56d392b67b`.

The first supplementary CPU canary was already running against r8 when static
review identified that Python's default URL opener permits HTTP and FTP redirects.
Its committed HTTPS starting URLs, exact lengths and SHA-256 checks protected the
downloaded model/runtime bytes, but did not enforce HTTPS throughout delivery.

The receiving implementation rejects non-HTTPS and credential-bearing initial
URLs and redirects. HTTPS signed CDN delivery remains supported. This resolves
the concrete transport-policy gap and removes the misplaced Bandit suppression;
the security baseline is not widened. Focused tests reject downgrade, file-scheme
and credential-bearing redirects while retaining valid signed delivery.

This change is recorded as `PB-PROTOCOL-2026.08-r9`. The original r8 lock is
retained verbatim in `benchmark/protocol/archive/v1-study-lock-r8.json`. The first
run and any receiving run retain their own exact commit, tree, protocol and
environment identities. Evidence from r8 is never relabelled as execution of r9.

Model weights, runtime release, licences, system/user prompts, nine tasks, seeds,
request/token/time budgets, scoring code, prospective panel and candidate task
commitment are unchanged. No model outcome was used to tune this correction. It
changes download transport enforcement, without changing the intended experiment
or authorising any empirical or production-eligibility promotion.
