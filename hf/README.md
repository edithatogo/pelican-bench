# Hugging Face topology

Target resources under `edithatogo`:

1. Dataset/benchmark: `edithatogo/pelican-bench`
2. Explorer Space: `edithatogo/pelican-bench-explorer`
3. OpenEnv Space: `edithatogo/pelican-bench-openenv`
4. Storage Bucket: raw traces, renders, Inspect logs and Trackio experiments

The versioned dataset remains the authoritative public record. Mutable Buckets
hold intermediate and large run artifacts; promoted release bundles are copied
into an immutable dataset revision. Model repositories may publish
`.eval_results/*.yaml` records that link to source traces. `setup_huggingface.py`
is dry-run by default and does not upload rights-controlled data.

Install the publishing client with `uv sync --locked --extra hub`. The explorer is
now a static HTML Space that inspects locally selected scorecards and results, with
no Python server or runtime dependency. Canonical SVG scoring stays in the existing
local `pelicanbench.explorer.evaluate` API; see [the explorer instructions](space/README.md).
The empty `explorer` installation extra remains for compatibility.

Publication stays dry-run by default. Select a prepared surface explicitly:

```bash
python scripts/setup_huggingface.py --target explorer --audit-only
python scripts/setup_huggingface.py --target dataset
```

Only a separately authorized `--apply` authenticates and writes. Before that, the
publisher validates the static asset allowlist and SDK and audits the actual locked
Hub client closure. The old orjson hold is removed from the explorer by eliminating
its Gradio runtime, not by ignoring advisories or declaring orjson fixed.
See [the dependency history](../docs/reproducible-environments.md#explorer-dependency-hold).

The optional OpenEnv transport now has a separately locked official SDK wrapper
and real client/server qualification. Its compute deployment remains held:
selecting it here for audit or apply fails before authentication until its image,
eligible account and actual live endpoint are qualified. The separate Gradio
human-study reference also remains unpublished and outside this static viewer;
production study, governance and dependency qualification are still required.

The development dataset and static explorer were actually published on 15 December
2026 and verified at immutable Hub revisions. Their receipts and the concrete
OpenEnv account-plan constraint are linked in
[the current publication status](../docs/hugging-face-architecture.md#publication-status).
Local preparation commands alone do not establish publication.
