# Reproducible environments

PelicanBench keeps four distinct environment records:

1. `pyproject.toml` declares supported Python and dependency ranges and optional capability groups.
2. The committed `uv.lock` records the reviewed, registry-resolved Python dependencies.
3. `constraints/reference-environment.txt` is a historical observation of one development environment. It does not override the lock.
4. Native-library versions, OCI image digests, SBOMs and run manifests identify the environment used for a particular execution or release.

## Installing the reviewed dependencies

```bash
python -m pip install uv==0.11.8
uv sync --locked --extra dev
source .venv/bin/activate
bash scripts/harness.sh
```

CI uses the same locked development extra. Its virtual environment is outside the checkout,
so tests that copy a repository do not copy the installed dependencies. The unused `analysis`
extra remains empty for compatibility. `hub` installs the publishing client; the separate
`explorer` extra contains Gradio and its UI dependencies. The scheduled full mutation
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

The optional `explorer` environment retains a security hold as of 15 December 2026.
Its Gradio dependency requires orjson; the audited locked orjson version has four reported
vulnerabilities with no released fix identified. The core, development and lightweight Hub
client environments do not depend on orjson. The existing publication workflow also uploads
Spaces, so it audits the complete locked `explorer` export before reaching any authenticated
write. Direct `scripts/setup_huggingface.py --apply` runs the same preflight before creating
an API client; its default dry run remains offline. An advisory is not ignored to obtain a
passing result.

See the primary advisory records for
[CVE-2026-120506](https://github.com/advisories/GHSA-x24x-6cph-g679) and
[CVE-2026-111186](https://github.com/advisories/GHSA-gxwc-9pfr-x84p).
Requalification requires a supported fixed dependency closure and a fresh successful audit;
the current lock preserves the prior orjson version rather than claiming that an unfixed
upgrade resolves these findings.

## Remaining release evidence

The historical missing-lock limitation is resolved. Stable release and scientific gates still
require the applicable immutable image, dependency-aware SBOM, clean-clone reproduction,
second-environment reproduction and manifest bindings. Fixture verification does not satisfy
prospective calibration or independent reproduction.
