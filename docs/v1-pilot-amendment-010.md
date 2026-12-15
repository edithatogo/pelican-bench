# V1 protocol amendment 010: retain failed response evidence

Recorded 15 December 2026 after inspecting the original supplementary CPU canary
[run 49459846362](https://github.com/edithatogo/pelican-bench/actions/runs/49459846362)
and before executing the receiving implementation.

## Observed limitation

The r8 run executed and retained all nine trial/error records. Seven responses
contained complete SVG documents, four passed the existing source/render checks,
three were rejected for unsupported style elements, and two reached the fixed
token limit without a complete SVG. The candidate failed the existing technical
qualification thresholds and remains ineligible.

The runner retained the extracted SVGs and response hashes for the seven complete
responses. It did not separately retain their original message bodies. The two
incomplete-SVG exceptions occurred before returning a generation record, leaving
neither a response body nor a response hash. Their error records remain valid
failure evidence; missing data are not reconstructed or treated as retained text.

## Instrumentation change

The local CPU canary now opts into bounded model-message retention before SVG
extraction. It retains the existing explicitly credential-redacted message text,
with a maximum of 65,536 UTF-8 bytes per trial. Longer responses are labelled
truncated, with separate complete-message and retained-prefix hashes. A response
that contains no available redacted text is recorded as unavailable.

Only a validated capture for the same task, seed and policy can enter a fixed new
response file. Exclusive file creation, confined paths and symlink checks protect
the destination. Run manifests and the offline qualification verifier bind the
policy, response status, byte counts and hashes. Transport headers, credentials,
request payloads and arbitrary provider metadata are not captured.

The policy is opt-in. Default runner output and qualification identities remain
byte-compatible with the earlier implementation. A retention-enabled identity
cannot resume the original r8 evidence as though its missing response bodies had
been captured. Regression checks compare default success, failure and rejected-SVG
artifacts with the previous implementation, and reverify the original r8 artifact
without changing any of its 129 files.

## Timing and interpretation

This is explicitly a post-outcome engineering amendment. It does not adjust model
weights, runtime, prompts, task selection, seeds, request/token/time budgets,
number of attempts, scorer, qualification thresholds or the prospective panel.
It does not grant scientific, human, release or production eligibility promotion.

The receiving lock is `PB-PROTOCOL-2026.08-r10`. The exact executed r8 lock remains
archived. The pre-outcome HTTPS correction produced a prepared r9 lock, also
archived; no r9 model execution is claimed. The next run identifies r10 and its
actual source checkout separately. Report its results alongside the original
negative canary, rather than selecting the better result or replacing the first.
