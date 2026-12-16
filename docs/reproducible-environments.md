# Reproducible environments

PelicanBench keeps four distinct environment records:

1. `pyproject.toml` declares supported Python and dependency ranges and optional capability groups.
2. The committed `uv.lock` records the reviewed, registry-resolved Python dependencies.
3. `constraints/reference-environment.txt` is a historical observation of one development environment. It does not override the lock.
4. Native-library versions, OCI image digests, SBOMs and run manifests identify the environment used for a particular execution or release.

## Installing the reviewed dependencies

```bash
python -m pip install --index-url https://pypi.org/simple \
  --require-hashes --only-binary=:all: --no-deps --force-reinstall \
  --requirement tooling/uv-bootstrap-requirements.txt
uv sync --locked --extra dev
source .venv/bin/activate
bash scripts/harness.sh
```

CI uses the same locked development extra. Its virtual environment is outside the checkout,
so tests that copy a repository do not copy the installed dependencies. The unused `analysis`
extra remains empty for compatibility. `hub` installs the publishing client; the
`explorer` extra is also empty because its viewer uses native static HTML/JavaScript.
The scheduled full mutation
campaign selects the `mutation` extra explicitly.

`--locked` fails when project dependency metadata and the lock disagree; CI must not regenerate
the lock during validation. The supported Python range remains a reviewed compatibility
decision. Renovate cannot replace `requires-python` with a single interpreter patch version.
See the [uv locking and syncing documentation](https://docs.astral.sh/uv/concepts/projects/sync/)
and [Renovate's PEP 621 dependency types](https://docs.renovatebot.com/modules/manager/pep621/).

## Updating the environment

Resolve a proposed update explicitly, review the diff, and qualify the resulting environment:

```bash
uv lock --python 3.14
uv sync --locked --extra dev
python scripts/generate_reference_environment.py
bash scripts/verify_clean_clone.sh HEAD artifacts/clean-clone-receipt.json
```

The renderer preparation evidence binds both `pyproject.toml` and `uv.lock`. A dependency or
build-configuration change therefore requires reviewed requalification and current evidence.
Preserve historical observations; changing a stored hash alone does not demonstrate that a
new environment reproduces its render or satisfies an empirical freeze.

Native libraries, build backends and optional tools are separate from the project dependency
lock. The SHACL lane installs its explicitly pinned engine; security tools run in separate
environments and audit the locked project installation. Their logs remain part of validation
evidence. A successful locked sync does not establish an immutable operating-system image.

### Native Cairo compatibility observed on macOS

The first macOS clean-clone run in PR #206 loaded the host's Cairo 1.18.6 and
failed the frozen render commitment for `diagnostic-t14-01-02.svg`; its source and
provenance checks passed. The preceding diagnostic and 985 tests passed. The
[failed job](https://github.com/edithatogo/pelican-bench/actions/runs/49394284765/job/152026546258)
and `benchmark/evidence/completion-2026-12-15/macos-cairo-1.18.6-failure.json`
retain this result. No successful receipt was issued.

[Cairo 1.18.6](https://cairographics.org/news/cairo-1.18.6/) changed rectangle
coordinates and rounding and regenerated affected reference images. This is a
specific candidate explanation for the observed geometric raster difference;
the failed run did not retain the failing pixels, so it is not a complete causal
experiment. The hash covers decoded RGBA, and this SVG contains no text.

The native qualification candidate builds the officially checksum-bound
[Cairo 1.18.4 source](https://cairographics.org/news/cairo-1.18.4/) in an isolated
runner directory. Homebrew remains untouched. `PB_CAIRO_LIBRARY_DIR` selects that
directory for the harness and receipt producer, and `PB_EXPECTED_CAIRO_VERSION`
requires the intended loaded version. macOS system shells can strip `DYLD_*`, so
both scripts reconstruct their library path from the ordinary `PB_*` setting.
The receipt records the observed Cairo version and selected library's binary hash.
Actual native checks must qualify the resulting pixels; this is not an immutable
image or a blanket recommendation to downgrade deployed graphics software.

## Checking the built wheel

```bash
uv build --wheel --out-dir dist
bash scripts/check_installed_wheel.sh dist/*.whl
```

The smoke check exports the runtime dependency closure from the reviewed lock with hashes,
creates a fresh environment, installs the wheel without resolving another dependency set,
and runs the console help and public fixture from a temporary working directory. It rejects
imports outside the fresh environment and verifies that the fixture produces a manifest,
SVG and rendered PNG. It does not require a source checkout for the packaged fixture.

Repository administration and study-planning commands still accept explicit workspace paths.
Installing a wheel does not create a benchmark workspace or grant permission to execute a
study or publish results.

## Explorer dependency hold

The original Gradio explorer closure was held on 15 December 2026 after a fresh
strict hashed audit found four advisories in orjson 3.12.0, without fixed versions.
The upstream latest release, 3.13.0, remained affected. This was not resolved by a
version upgrade, downgrade or advisory exception.

The explorer now uses the official [static Space SDK](https://huggingface.co/docs/hub/spaces-sdks-static).
It imports local scorecard/results files, retains unscored failures, filters the
recorded task/model/outcome and displays JSON as text. It does not upload or render
untrusted source. The prior hosted SVG-evaluation feature remains available as the
unchanged local `pelicanbench.explorer.evaluate` API, documented in
[`hf/space/README.md`](../hf/space/README.md). No scoring logic was ported to JavaScript.

Removing Gradio removes orjson and its other exclusive dependencies from the lock.
The empty `explorer` extra preserves installation compatibility. The publisher now
audits the actual locked `hub` closure, validates the static asset allowlist/SDK,
and rejects the separately unqualified OpenEnv compute deployment before authentication. Use
`python scripts/setup_huggingface.py --target explorer --audit-only` for this check.
Its default dry run remains offline. A passing audit establishes only the checked
local dependency closure, not remote deployment or scientific release readiness.

See the primary advisory records for
[CVE-2026-120506](https://github.com/advisories/GHSA-x24x-6cph-g679) and
[CVE-2026-111186](https://github.com/advisories/GHSA-gxwc-9pfr-x84p).
The discoverers' [primary advisory](https://blog.trailofbits.com/2026/12/10/unpatched-critical-vulnerabilities-in-orjson/)
recommends removing the dependency where possible and warns against downgrading as
a workaround. The separate Gradio human-study reference remains unpublished; it
requires its own supported, audited runtime and study controls before production use.

The later optional OpenEnv leaf is distinct from that removed explorer runtime.
Its official SDK requires an orjson interface; it uses the vendor-supported,
exactly pinned MeteorJSON compatibility distribution with its own runtime guard
and full hashed dependency audit, preserving the original failed audit as evidence.
It does not reintroduce orjson into the runner or static viewer. See
[`hf/openenv/README.md`](../hf/openenv/README.md) for the exact qualification,
maintenance expiry and deployment limits.

## Remaining release evidence

`scripts/verify_clean_clone.sh` checks out an exact committed revision, initializes
the pinned Conductor submodule and creates a fresh external environment with
`uv sync --locked --extra dev`. It retains the complete harness log alongside its
receipt, records the actual verification time separately from `SOURCE_DATE_EPOCH`,
and binds the commit/tree, project/lock hashes and observed installed packages.
Release packaging rejects missing, mismatched or changed evidence before replacing
an existing output directory. Choose a new output path for each verification run.

The Clean-clone reproduction workflow runs this same script on Linux and macOS,
then compares validated receipts, the source and dependency identities, and exact
fixture replay artifacts. A passing comparison is technical E2 reproduction across
observed environments. It does not establish independent scientific reproduction,
an immutable operating-system image or a published release.

The SPDX source inventory describes Git-tracked files and the reviewed universal
Python lock, including optional and platform candidates. Installed-package versions
are recorded separately in each clean-clone receipt; the scene workflow produces
its own JavaScript SBOM. Historical reference constraints do not supply current
release dependency versions.

The historical missing-lock limitation is resolved. Stable release and scientific gates
still require the applicable immutable image, authorized release attestations,
independent verification of the published release and empirical study evidence.
Fixture verification does not satisfy prospective calibration or independent reproduction.
