# Hugging Face architecture

## Surfaces

PelicanBench defines three separately versioned Hub surfaces. The reviewed
publisher currently exports two development snapshots:

1. `edithatogo/pelican-bench`, a dataset containing the existing public task
   definitions, task/scorecard/manifest JSON schemas, the dataset card, evaluation
   configuration and first-party licence. Every exported task must explicitly be
   public and have a unique identity. The snapshot contains no historical artwork,
   hidden tasks, model results, ratings or participant records.
2. `edithatogo/pelican-bench-explorer`, a static HTML Space for importing local
   scorecards and runner records, filtering by task/model/outcome, and inspecting
   reported values and original JSON. It retains unscored failures and does not
   infer empirical validity from imported evidence labels.
3. `edithatogo/pelican-bench-openenv`, a separately packaged optional environment
   for scripted PelicanCanvas actions. Its official OpenEnv client/server transport
   is exercised independently of the benchmark runner. Compute deployment remains
   held and is not included in either development snapshot.

The dataset and explorer include a publication manifest with the exact GitHub
source commit and every exported file's size and SHA-256. The explorer reads only
locally selected files; it does not fetch the dataset. Neither surface may contain
sealed tasks, credentials or unversioned normative scores. These E2 engineering
snapshots do not constitute an empirically qualified benchmark release.

The `hub` installation extra contains only the Hub publishing client. The explorer
has no Python or npm runtime dependencies; its `explorer` extra is empty for
compatibility. Hosted SVG evaluation was replaced by artifact inspection. The same
canonical Python `pelicanbench.explorer.evaluate` API remains available locally;
there is no browser reimplementation of the score. The explorer makes no uploads,
remote data fetches, rendering calls or study submissions.

The publisher selects dataset/explorer explicitly, validates the static asset and
SDK contract, and audits the actual locked Hub client closure before authentication.
The pinned OpenEnv image and its default-server replay have passed the actual
hosted qualification recorded in
`benchmark/evidence/track-completion-2026-12-15/t11-openenv-hosted-9d68ddf-receipt.json`.
Compute publication still fails preflight pending eligible provider runtime and
actual endpoint verification. The separate Gradio
human-study reference remains unpublished and unqualified. The optional OpenEnv
leaf has its own dependency lock, runtime compatibility guard and qualification
workflow; none is added to the core runner or static explorer dependency closure.
See [the explorer migration and advisory history](reproducible-environments.md#explorer-dependency-hold)
and [the OpenEnv runtime boundary](../hf/openenv/README.md).

Publication refuses unmanaged files on the remote target, uses its current commit
as the upload parent, and reads every exported byte back at the resulting immutable
Hub revision. Successful receipts are retained as
`<surface>-<remote-revision>-receipt.json`; re-publication of the same snapshot is
idempotent and a conflicting receipt cannot overwrite existing evidence. A failed
attempt creates no success receipt. A retained earlier receipt proves only its
named revision and never the outcome of a later attempt.

## Storage and jobs

Large mutable traces, temporary renders and checkpoints belong in short-lived job storage
or a mutable Bucket. A release workflow promotes validated artifacts into the versioned
dataset after rights, schema, scorer and manifest checks. The release record retains the
source job/run identity and content hashes.

## Model discovery and first-party assets

Discovery produces candidates, not automatic entries on a leaderboard. Capability,
revision, licence, remote-code, duplicate-family, runtime-profile, canary, budget and
publication gates determine eligibility. “Every model” means every eligible model, with
failures and exclusions retained.

The current first-party lane records Dylan's MLX and PEFT Qwen3 Hermes adapters and their
runtime prompt profile. Neither is yet eligible for the prospective SVG pilot. Their
strict-tool-call training dataset is recorded as provenance only and is firewalled from
PelicanBench task generation, scorer calibration and human evaluation.

The remaining first-party Hub datasets and existing Spaces were reviewed by family. Domain
archives and unrelated applications are intentionally not PelicanBench dependencies.

## Publication status

On 15 December 2026 the reviewed development snapshots from GitHub source
`53efee37b0d33df01c1c3d449c1e0a56d392b67b` were published through the authenticated
connector and every exported file was read back at its immutable Hub revision:

- [Development dataset](https://huggingface.co/datasets/edithatogo/pelican-bench):
  eight files at `bae6bd8cbb1f87894e4e17860f5c8109c672fbb7`.
- [Static explorer](https://huggingface.co/spaces/edithatogo/pelican-bench-explorer):
  five files initially at `29ee79665330ca4c96755f9592d8213d7cd1d6ab`, superseded by
  the repaired source `f86eec47` at immutable Hub revision
  `38870c9bbbc083b9d4fe5641b5e7ec88b603ba23`.
  Its [live static application](https://edithatogo-pelican-bench-explorer.static.hf.space/index.html)
  is RUNNING and returned HTTP 200; served JavaScript and CSS match the source.
  Hugging Face adds platform metadata/bootstrap content to the served HTML.

The current personal account reports `isPro:false`. The requested OpenEnv Space
is not found or not visible to the connected account. The provider's
[current Spaces documentation](https://huggingface.co/docs/hub/spaces-overview)
requires a paid personal plan to create a Docker Space, even on CPU Basic with
zero hourly compute cost. No plan, billing arrangement or hardware upgrade was
activated. The static explorer does not require that compute entitlement.

Immutable receipts and the bounded deployment preflight are retained under
`benchmark/evidence/track-completion-2026-12-15/`. The previous missing-upload-tool
limitation is superseded by the actual dataset/explorer publication. The OpenEnv
deployment, governed participant service and scientific release remain separate.

## Release gates

A Hub release requires:

- immutable GitHub source commit and benchmark tag;
- successful remote CI and artifact attestations;
- rights-cleared artifact allowlist;
- dataset/benchmark/scorer cards;
- model and runtime registry snapshot;
- run, failure and evaluation manifests;
- repository-standards verification receipt;
- content-addressed publication manifest and checksums; and
- post-upload validation against the exact Hub revision.
