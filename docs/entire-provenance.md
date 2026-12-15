# Entire and scientific provenance

`.entire/settings.json` enables Entire project provenance from the repository’s first commit. `scripts/bootstrap_entire.sh` installs agent hooks once the official CLI is present. Entire checkpoints preserve prompts, responses, tool calls, and changed files on a separate branch.

Entire does not replace an evaluation run manifest. A benchmark run remains reproducible without Entire and records task release, source commit, model revision, adapter, prompts, seed, environment digest, costs, artifacts, scores, and hashes. Development-session material may be private even when the benchmark repository is public.

## Runtime preflight — 15 December 2026

The official `entireio/cli` v0.14.0 Linux binary was downloaded at its immutable
release URL and verified against the provider's archive SHA-256 and exact byte
length. The actual CLI reports version 0.14.0, Go 1.27.5 and linux/amd64. Its
generated Codex hooks add session-end and subagent lifecycle handling and check
that the installed CLI can execute before session-start capture.

The current workspace uses a local configuration with telemetry and automatic
checkpoint uploads disabled. Existing session history was not imported. Actual
`entire status --json` reports an enabled repository, no active sessions and
`trust_review_needed` for the Codex hooks. The supported Codex runtime must review
and trust those hooks before a real session can establish development-checkpoint
evidence. Earlier work is not retrospectively reconstructed. Optional Claude Code
hooks remain reported as outdated and were not qualified by this Codex preflight.

The observed identity, archive/binary hashes, hook hash and remaining requirements
are retained in
`benchmark/evidence/track-completion-2026-12-15/entire-runtime-preflight.json`.
No transcript was uploaded to the public benchmark repository.
