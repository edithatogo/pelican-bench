# Conductor upstream provenance

The workspace plugin is a Git submodule. Its candidate source is
`gemini-cli-extensions/conductor@6e8f9a860bcdd6a2c423473c12e745200688c633`
(`conductor-v0.4.1-18-g6e8f9a8`). The upstream gitlink is immutable in each
PelicanBench commit. The lock binds every tracked upstream file, the six local
adapters and the independent reconciliation review. PelicanBench rules remain in
`.agents/skills/conductor-*` and `.agents/rules/pelicanbench.md` so updating the
submodule cannot overwrite project policy.

Run `bash scripts/refresh_conductor.sh` to initialize the indexed gitlink and
validate the accepted installation. The helper follows that recorded Git
dependency; it never fetches a moving branch or restores a separate hardcoded
commit. The existing harness runs `scripts/sync_conductor_install.py --check`.

## Updating the dependency

Renovate owns discovery and gitlink update PRs. On an update branch, run:

```bash
bash scripts/refresh_conductor.sh --proposal
```

This prints source and adapter hashes, the old/new commit pair and changed
upstream paths. It is read-only after submodule initialization and always labels
the proposal `review_required`. A missing historical commit must be fetched
explicitly before comparing it; the helper does not use the network to repair
missing review evidence.

An authorized implementing agent compares the entire upstream diff and reconciles
the local adapters. An independent agent or human reviews the result. Preserve
local benchmark, rights, verification and promotion requirements. Update the
adapter metadata, complete file hash maps and `.conductor/vendor/REVIEW.json`,
then bind the exact receipt bytes in `UPSTREAM.lock.json` as one reviewed change.
There is no command that accepts a proposal, overwrites local skill bodies or
manufactures an independent review.

The check rejects a bot-only gitlink change, stale adapter metadata, changed or
omitted source/adapter bytes, uninitialized or dirty source, and a missing,
pending or stale review. A receipt records an actual review; it is not a signature
or a replacement for protected PR checks. Ordinary engineering review can use
authorized agents. Existing human decisions for benchmark promotion remain in
force.

The 16 December candidate changes only eleven URLs in the upstream setup
catalogue. All six primary upstream prompts and all six local adapter bodies
are unchanged. `REVIEW.json` records the independent review state explicitly;
do not describe a pending result as an accepted installation. This mechanism
does not update a separate global or marketplace installation.
