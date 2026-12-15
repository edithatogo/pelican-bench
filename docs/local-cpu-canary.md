# Local CPU SVG canary

This workflow supplies a real, bounded model execution path using GitHub Actions,
as requested by the repository owner. It downloads the official Qwen3-4B GGUF
Q4_K_M weights and a pinned llama.cpp CPU server, verifies their exact bytes,
starts a loopback-only server and executes the existing nine canonical SVG
canaries. No provider key, inference account or paid hardware is required.

## Fixed candidate and execution scope

The candidate is `Qwen/Qwen3-4B-GGUF:Q4_K_M`, a distinct quantized model identity.
It is not either first-party Hermes adapter and does not join or replace the
frozen prospective model panel. The supplementary plan reuses the existing plan
builder, qualification executor and retained-evidence verifier. Canonical task
bytes, their commitment, scorers, thresholds and human-study scope are unchanged.

| Input | Immutable identity |
|---|---|
| Official GGUF repository | `Qwen/Qwen3-4B-GGUF` at `bc640142c66e1fdd12af0bd68f40445458f3869b` |
| Weights | `Qwen3-4B-Q4_K_M.gguf`; 2,497,280,256 bytes; SHA-256 `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5` |
| Runtime | llama.cpp `b13304`, source `2dbf557c41a1969a54e1118c9db61c1617ad84b1` |
| CPU archive | 24,341,592 bytes; SHA-256 `d7de277f65d7238fd8751d9e784e20a87e6db1b2c89204f0d042378ad310c805` |
| Runtime profile | `qwen3-4b-gguf-q4-cpu-no-think-v1` |
| Request budget | Nine requests, no retries, at most 2,048 generated tokens per request |
| Runtime limits | CPU only; four threads; one request slot; context 4,096; 480-second request timeout; server stopped after 75 minutes; 90-minute workflow timeout |
| Provider charge | USD 0; inference occurs inside the standard public repository runner |

The runtime disables reasoning through llama.cpp's supported template controls;
this accommodation is recorded separately from the benchmark prompts. Model and
runtime licenses are retained with their immutable checksums. These source files
were inspected before implementation: [model license](https://huggingface.co/Qwen/Qwen3-4B-GGUF/blob/bc640142c66e1fdd12af0bd68f40445458f3869b/LICENSE),
[runtime license](https://github.com/ggml-org/llama.cpp/blob/2dbf557c41a1969a54e1118c9db61c1617ad84b1/LICENSE),
and [server interface](https://github.com/ggml-org/llama.cpp/blob/2dbf557c41a1969a54e1118c9db61c1617ad84b1/tools/server/README.md).
Weights and runtime binaries are not uploaded as evidence artifacts.

## Invocation

A dry run builds the separate nine-cell plan without downloading or invoking a model:

```bash
python scripts/run_local_cpu_canary.py
```

Execution is available through `.github/workflows/local-cpu-canary.yml` for a
same-repository PR targeting main or a manual dispatch on main. Fork PRs, private
repositories, arbitrary events and local invocations are rejected. The workflow
uses read-only repository permission and does not receive provider credentials.
It requires a clean committed checkout and a current protocol lock containing the
new workflow, configuration, profile, script and this document.

The owner authorization is the existing instruction to use GitHub Actions and
complete the remaining tracks. The receipt records that basis and the exact
runtime scope; it does not impersonate a separate human reviewer or claim a
signature. New model/runtime choices require a new reviewed configuration and
protocol amendment before execution.

## Evidence and interpretation

The uploaded `local-cpu-canary-evidence` artifact contains source/protocol identity,
the separate qualification plan, immutable resource identities and licenses,
measured runtime, server invocation/logs, exact scoped authorization record and
all completed per-cell success/failure receipts. Successfully generated SVGs,
renders, scores and run manifests are verified with the existing retained-evidence
checker. Incomplete infrastructure execution remains a failed job with available
diagnostics retained.

From protocol r10, the canary explicitly retains each available, credential-redacted
model-message body before SVG extraction, including an incomplete SVG response.
Each trial has a 65,536-byte UTF-8 storage bound. A longer response is labelled
truncated: its retained-prefix byte hash is separate from the complete redacted
message hash. Missing textual responses are labelled unavailable. These artifacts
and their retention policy are bound to the run manifest and offline verifier;
HTTP headers, credentials and request payloads are excluded. This policy changes
evidence storage only, with the same prompts, requests, token limits and scoring.

The original r8 run retains its original limitations: seven extracted SVGs and
response hashes, two incomplete-response error records, and no separately retained
original message bodies. The later policy does not reconstruct those missing
bodies or relabel the first run. See `docs/v1-pilot-amendment-010.md`.

A green job means nine retained execution records verified. The summary separately
reports whether the model passed the existing technical qualification gates.
Failures remain in the denominator. This technical canary is E2 evidence; it does
not establish semantic validity, participant calibration, empirical study results,
independent reproduction or automatic model eligibility. The prospective panel
and frozen T14 material remain unchanged.
