# Python version authority

PelicanBench's Python distribution gets its version from Git through Hatchling,
`hatch-vcs` and `setuptools-scm`. `pyproject.toml` declares the version dynamic.
There is no independently maintained package, runtime, citation or CodeMeta
release number. This migration applies to future builds of this source; it does
not rewrite a historical tag or establish that a release has been published.

## Release and development identities

Release tags start with `v` and contain three numeric components. Stable, alpha,
beta and release-candidate forms are supported. Python's normalized version is
used in wheel metadata, source-distribution metadata, runtime reporting,
generated citation metadata, release manifests and the source/lock SBOM.

| Git tag | Python and generated citation version |
| --- | --- |
| `v1.2.3` | `1.2.3` |
| `v1.2.3-alpha.1` or `v1.2.3a1` | `1.2.3a1` |
| `v1.2.3-beta.2` or `v1.2.3b2` | `1.2.3b2` |
| `v1.2.3-rc.3` or `v1.2.3rc3` | `1.2.3rc3` |

Use one tag spelling for each release. The build uses `guess-next-dev` and
`node-and-date`: a commit after an alpha tag receives the next alpha development
version, its distance from that tag and a Git node suffix. A dirty build also
has a date suffix. `SOURCE_DATE_EPOCH` fixes that date for reproducible checks;
without it the build tool uses its supported current-time convention. A dirty
version is a development identifier, not a content digest. Artifact hashes and
source receipts retain byte identity.

The existing `v0.6.0-alpha.1` tag and its historical `0.4.0a1` package metadata
remain unchanged. That mismatch remains a historical release limitation. The
tag is a development-history anchor for the new versioning scheme, not proof
that the old release met today's acceptance criteria. No tag, release or
archival deposit is authorized by installing this versioning mechanism.

## Installed and source-only use

An installed wheel or editable distribution supplies
`importlib.metadata.version("pelicanbench")`. `pelicanbench.__version__` reads
that same value lazily, and the console command `pelicanbench --version` reports
it. Neither runtime path runs Git or imports a build dependency.

```bash
uv sync --locked --extra dev --python 3.14
uv run --locked pelicanbench --version
```

The uv build cache includes both the commit and tags, as well as
`pyproject.toml`. Changing commits or adding a tag to the same commit refreshes
the installed metadata on the next locked sync, without putting a commit's
development version in `uv.lock`. Editable metadata describes the last build;
after uncommitted edits, explicitly rebuild it when the dirty identity matters:

```bash
uv sync --locked --extra dev --reinstall-package pelicanbench --python 3.14
```

The documented T09 statistical reference environment can still import source
through `PYTHONPATH=src` without installing the Python 3.14 distribution into its
separate Python 3.12 runtime. An ordinary source import does not request package
version metadata. Explicitly requesting `pelicanbench.__version__`, including
`from pelicanbench import __version__`, without installed distribution metadata
raises `importlib.metadata.PackageNotFoundError` with
`No package metadata was found for pelicanbench`. The reference workflow must
record its source commit and its own environment contract; the package does not
invent a release version for that workflow.

## Git history and archives

Normal build jobs check out complete Git history. Some frozen workflows retain
their original shallow-checkout configuration. For a development build,
`setuptools-scm`'s `fetch_on_shallow` pre-parse step runs checked
`git fetch --unshallow` against that checkout's origin before deriving metadata.
This is build-time Git network access, independent of uv dependency caching.
A failed fetch fails the build. No guessed fallback version is configured.
Users needing a fully offline build should obtain complete Git history first.

Release preflight is stricter: it requires complete history, a clean checkout,
and a requested tag that points at its exact commit before dependencies are
installed. SCM override environment variables are rejected. The publication
job repeats those checks without importing project or build code.

A built source distribution retains its authoritative version in `PKG-INFO`
and can rebuild a wheel without Git. A plain copied source tree or generic
source archive without Git or source-distribution metadata fails version
discovery. Use a clone or the actual built source distribution for an
installation. The complete release's Git bundle and history archives continue
to preserve their existing reproduction roles.

## Generated release metadata and handoff

Repository `CITATION.cff` and `codemeta.json` are version-free software metadata
templates. They still describe the project and its authors accurately, while
release-specific versions are supplied mechanically:

```bash
python3 -I -S scripts/check_release_inputs.py versions --tag "$RELEASE_TAG"
uv build --out-dir dist
python3 -I -S scripts/check_release_inputs.py metadata \
  --tag "$RELEASE_TAG" --output dist
python3 -I -S scripts/check_release_inputs.py distributions \
  --tag "$RELEASE_TAG" --asset-directory dist
bash scripts/check_installed_wheel.sh dist/*.whl
```

The generated metadata adds only the normalized release version. It does not
invent release dates, persistent identifiers or publication claims. A release
publication bundle receives the same generated files before its inventory and
hashes are produced. Ordinary draft publication bundles retain the version-free
project template.

The dependency-free distribution check reads exactly one wheel and source
distribution as bounded archive data, checking their package name and version.
It compares generated citation documents with the source templates plus the
same normalized tag version. The installed-wheel check creates a fresh locked
runtime outside the checkout, verifies wheel metadata, installed metadata,
runtime and CLI identity, then runs the existing rendered fixture.

The source/artifact handoff schema is now `pelican-release-handoff/2`. Both
sealing and privileged verification repeat the distribution checks and bind the
additional versioning/release source files. The existing exact file inventory,
checksums, workflow/run-attempt binding and immutable publication protections
remain operative. Historical receipts retain their original schemas and source
bindings; they are not silently rewritten as new evidence.

## Qualification and compatibility decision

After the normal build and installed-wheel check have populated the reviewed uv
cache, run the bounded qualification:

```bash
python scripts/qualify_python_version.py \
  --output artifacts/python-versioning-qualification.json
```

It copies the actual Python package and build configuration into an isolated
fixture repository. Synthetic tags exist only there. It builds and installs a
tagged wheel, rebuilds and installs from its source distribution without Git,
compares wheel bytes, installs an untagged development wheel, and checks locked
editable metadata after a new commit and a new tag. It also checks dirty-source
rejection, shallow-source release rejection, successful local history deepening,
an inaccessible origin and source without version metadata. Dependency operations
are offline and the fixture lock must remain byte-identical. Receipts include
source hashes, bounded command output and retained artifact digests. Failures
produce an explicitly failed receipt.

This is an engineering and provenance migration. Distribution and release-envelope
versions intentionally change, so newly generated software artifacts and their
hashes can change. Benchmark task commitments, protocol versions, scorer and
renderer identifiers, score calculations and the 61 locked protocol input files
are outside this migration and must remain unchanged. Existing frozen evidence
is interpreted using its recorded source and environment, not today's package
version. Local qualification is E2 fixture evidence; full-harness reception,
actual published releases, attestations and independent study reproduction keep
their separate gates.

## Implementation references

- [Hatch-VCS version source and editable-install behavior](https://github.com/ofek/hatch-vcs/blob/v0.5.0/README.md)
- [setuptools-scm 9.2.2 Git pre-parse implementation](https://github.com/pypa/setuptools-scm/blob/v9.2.2/src/setuptools_scm/git.py)
- [uv dynamic metadata cache keys](https://docs.astral.sh/uv/concepts/cache/#dynamic-metadata)
- [Repository product metadata standard](https://github.com/edithatogo/repository-standards/blob/157e069251cab0eeb1aa1a894bcc8e5d40ecfe9e/docs/repository-product-metadata-standard.md)
