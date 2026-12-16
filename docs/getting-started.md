# Getting started

The [README quick start](../README.md#quick-start) runs one trusted SVG fixture.
This guide explains the environment, expected outputs and the next commands.

## Prerequisites

| Requirement | Purpose |
| --- | --- |
| Git with submodule access | Retrieves the exact Conductor plugin commit required by repository validation. |
| Python 3.14 | The principal CI interpreter. `pyproject.toml` permits 3.14 or later; that does not establish qualification of every later interpreter. |
| uv 0.13.15 | Matches principal CI. Install it in an environment you control using the hash-enforcing README command and [reviewed wheel hashes](../tooling/uv-bootstrap-requirements.txt). |
| Native Cairo library | Required by CairoSVG to produce PNGs. Building dependencies may also require a C compiler, Python headers and libffi headers. |

[CairoSVG's installation guidance](https://cairosvg.org/documentation/#installation)
describes platform packages. Linux distributions provide Cairo and development
headers; Homebrew provides `cairo` and `libffi` on macOS; Windows requires a Cairo
installation and a compatible build environment when wheels are unavailable.
The README shell commands target Linux/macOS or a compatible POSIX environment.
The native clean-clone lane covers Linux and macOS; Windows is not established
by those receipts.

Network access is needed to obtain source, Python when managed by uv, and locked
packages. The fixture itself needs no external model service, credentials or GPU.
The resolver bootstrap accepts only reviewed binary wheel bytes and does not
upgrade pip. If your operating system manages Python and prevents package
installation, use a Python virtual environment first. The
[bootstrap integrity notes](../tooling/README.md) describe the update procedure
and the distinction between admitted wheels and qualified platforms.
Optional 3D/video routes additionally require Node.js, Chromium, Blender and,
for video, FFmpeg/ffprobe; follow the [programme overview](programme-overview.md).

An existing checkout can initialise its pinned plugin with:

```bash
git submodule update --init --recursive
```

## Inspect a fixture run

| Path within the run directory | Meaning |
| --- | --- |
| `outputs/` | Original SVG artifact. |
| `renders/` | Canonical PNG produced from the accepted SVG. |
| `scores/` and `results.jsonl` | Dimension scorecards and structured result rows. |
| `semantic-assessments/` | Assessments bound to render hashes; the fixture uses a fixed assessor. |
| `judge-firewall/` | Recorded assessment-input policy decisions. |
| `trials.jsonl`, `evaluations.jsonl`, `failures.jsonl` | Generation, evaluation and failure records. |
| `scorer-manifest.json` | Scorer, assessor and policy identities. |
| `run-manifest.json` | Run identity, artifact hashes and recorded environment/configuration. |
| `prov.jsonld`, `ro-crate-metadata.json` | Machine-readable provenance and research-object metadata. |
| `reproduce.sh` | Verification instructions accompanying the retained artifacts. |

Choose a fresh `--output` directory for each attempt so old artifacts cannot be
mistaken for the current run. The fixture's environment identity is explicitly
`local-fixture`; it is not an immutable qualified renderer image or a prospective
model experiment.

## Validate the candidate and inspect plans

Run these from the repository root after installing the development extra:

```bash
uv run --locked --extra dev pelicanbench validate-v1-candidate
uv run --locked --extra dev pelicanbench release-readiness --profile v0.4-alpha
uv run --locked --extra dev pelicanbench ecosystem-audit --output artifacts/ecosystem-audit.json
uv run --locked --extra dev pelicanbench model-registry-status
uv run --locked --extra dev pelicanbench plan-model-qualification --output artifacts/model-qualification-plan.json
uv run --locked --extra dev pelicanbench plan-judge-qualification --output artifacts/judge-qualification-plan.json
uv run --locked --extra dev pelicanbench plan-prospective-pilot --output artifacts/prospective-pilot-plan.json
uv run --locked --extra dev pelicanbench scorer-challenges \
  --source benchmark/fixtures/svg/pelican-bicycle-valid.svg \
  --output artifacts/scorer-challenge-report.json
```

A generated plan does not execute model calls or establish their qualification.
An alpha readiness result does not satisfy the V1 release profile. Follow
[model qualification](qualification-actions.md) and
[human-study preparation](human-calibration-preparation.md) for their respective
execution and acceptance requirements.

## Run the engineering harness

```bash
uv run --locked --extra dev bash scripts/harness.sh
```

The harness checks tests, coverage, repository contracts, deterministic outputs,
rights boundaries and available quality tools. Its log records unavailable
optional toolchains. Retain those records and inspect the required hosted checks
before describing the full engineering gate as passed. See
[quality engineering](quality-engineering.md).

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Unsupported Python or syntax error | Confirm the command uses Python 3.14 and recreate the project environment with the documented `--python 3.14` selection. |
| Cairo cannot be loaded | Install the native library and ensure the operating-system loader can find it; the Python package alone may be insufficient. |
| A frozen render hash differs on macOS | Check the [recorded Cairo compatibility finding](reproducible-environments.md#native-cairo-compatibility-observed-on-macos). Do not rewrite an expected hash to make validation pass. |
| The lock is out of date | Check for an incomplete checkout or an intentional dependency edit. Review lock updates separately; ordinary validation must not regenerate it. |
| Validation reports a missing Conductor plugin | Initialise the submodule at its recorded commit using the command above. |
| A qualification or release gate remains blocked | Read the named requirement; fixtures and plans cannot supply missing empirical, human or remote evidence. |

`--locked` preserves the dependency selection and verifies its agreement with
project metadata. `--frozen` skips that agreement check, as explained in the
[uv documentation](https://docs.astral.sh/uv/concepts/projects/sync/).
For exact environment and release-reproduction requirements, see
[reproducible environments](reproducible-environments.md).

For unresolved problems, follow [SUPPORT.md](../SUPPORT.md) with the commit,
environment, command and smallest safe reproduction.
