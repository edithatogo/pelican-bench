# PelicanBench

[![CI](https://github.com/edithatogo/pelican-bench/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/edithatogo/pelican-bench/actions/workflows/ci.yml)
[![Quality](https://github.com/edithatogo/pelican-bench/actions/workflows/quality.yml/badge.svg?branch=main)](https://github.com/edithatogo/pelican-bench/actions/workflows/quality.yml)
[![Security](https://github.com/edithatogo/pelican-bench/actions/workflows/security.yml/badge.svg?branch=main)](https://github.com/edithatogo/pelican-bench/actions/workflows/security.yml)

**Research infrastructure for reproducible evaluation of visual generation,
editing and tool use.** PelicanBench starts with a pelican riding a bicycle, then
varies animals, mobile objects and their interactions to study compositional
generalisation. It records source, renders, scores, failures and provenance so
an experiment can be inspected beyond a selected final picture.

**Research alpha.** Python package versions [derive from Git](docs/python-versioning.md);
`pelicanbench --version` reports the installed build's identity. The implemented
fixture paths have E2 engineering evidence. A validated V1 leaderboard still
requires the applicable prospective, human-calibration, publication and
independent-reproduction evidence.
The [evidence status](conductor/status.md) and
[release blockers](conductor/release-blockers.json) record those requirements.
CI badges describe workflow results, not scientific validation.

[![fair-software.eu](https://img.shields.io/badge/fair--software.eu-%E2%97%8F%20%20%E2%97%8F%20%20%E2%97%8B%20%20%E2%97%8F%20%20%E2%97%8B-orange)](https://fair-software.eu)

Partial FAIR scanner observation, **16 December 2026**: source, licence and
citation detected; registry and checklist not detected. The
[retained observation and limits](docs/fair-software.md#observed-badge-status)
keep assessment provisional; preservation and owner acceptance remain open.
This badge does not claim FAIR certification.

[Quick start](#quick-start) · [Documentation](#documentation) ·
[Research programme](docs/programme-overview.md) · [Contributing](CONTRIBUTING.md) ·
[Support](SUPPORT.md) · [Accessibility](ACCESSIBILITY.md) · [Citation](#citation)

## What this repository provides

| Capability | What you can inspect or run |
| --- | --- |
| SVG evaluation | Bounded source inspection, canonical rendering, artifact diagnostics and render-bound semantic assessments. |
| Experimental design | A [113-prompt V1 candidate](docs/benchmark-card.md#candidate-v1-design), qualification plans and staged human-calibration preparation. |
| Reproducibility | Content-addressed run manifests, JSON/JSONL results, W3C PROV, RO-Crate metadata and verification commands. |
| Research extensions | Separate repair, agentic drawing, 3D and video contracts with trusted reference fixtures. |
| Engineering assurance | Locked dependencies, adversarial fixtures, coverage and type gates, privacy checks and protected PR integration. |

The public heritage prompt is reported separately from the dynamic challenge
set. Direct image generation, source generation and tool-using agents retain
separate conditions. Intended uses and limitations are in the
[benchmark card](docs/benchmark-card.md).

## Quick start

### Installation

Use Git, **Python 3.14** and the native **Cairo** library. The package declares
Python 3.14 or later; the principal CI lane uses 3.14. Follow the
[platform prerequisites](docs/getting-started.md#prerequisites) if Cairo is not
already installed. These POSIX shell commands use the CI-pinned uv.

```bash
git clone --recurse-submodules https://github.com/edithatogo/pelican-bench.git
cd pelican-bench
python -m pip install --index-url https://pypi.org/simple \
  --require-hashes --only-binary=:all: --no-deps --force-reinstall \
  --requirement tooling/uv-bootstrap-requirements.txt
uv sync --locked --extra dev --python 3.14
```

### Usage

From the repository root, validate the workspace and run the public fixture:

```bash
uv run --locked --extra dev pelicanbench validate-repo
uv run --locked --extra dev pelicanbench run-fixture --output runs/quickstart
```

Use a fresh output directory for each run. After installation, this fixture
runs locally without a model account, API key or GPU. It uses a project-authored
SVG and a fixed semantic assessor to check the pipeline; its scores cannot rank
models.

Inspect `runs/quickstart/renders/` for the PNG and `outputs/` for the SVG.
`results.jsonl`, `run-manifest.json`, `prov.jsonld` and `ro-crate-metadata.json`
retain the result and provenance. See [getting started](docs/getting-started.md)
for the output map, additional commands and troubleshooting.

The reviewed dependency set is in [uv.lock](uv.lock). `--locked` rejects a
project/lock mismatch without changing the lock. Native runtime differences
still matter for exact render hashes; see
[reproducible environments](docs/reproducible-environments.md).

## How evaluation works

```mermaid
flowchart TD
    T["Versioned task"] --> A["Model or fixture adapter"]
    A --> S["Bounded SVG inspection"]
    S --> R["Canonical render"]
    S --> Q["Artifact diagnostics"]
    R --> J["Render-bound semantic assessment"]
    H["Human calibration"] -.-> J
    J --> C["Dimension scorecard"]
    Q --> C
    C --> M["Manifest and research metadata"]
```

Author-controlled SVG labels, comments and invisible elements do not earn
semantic credit. Animal, object and interaction scores require an assessment
bound to the canonical render. The original scoring exploit and its regression
cases remain available in the [scorer challenges](benchmark/scorer-challenges/).
The [assurance case](benchmark/assurance-case.json) defines the evidence needed
to advance those claims.

## Reference examples

The 3D extension retains native sources, fixed views and verification receipts.
These are trusted engineering fixtures; they are not model-generated benchmark
results or live application qualification.

![Initial, frame-colour edit and opposite-side views of the trusted pelican-bicycle fixtures from Three.js and Blender.](benchmark/evidence/advisory/t21/contact-sheet.png)

Explore the [reference evidence](benchmark/evidence/advisory/t21/README.md),
[cycling-context clips](benchmark/evidence/advisory/t21/cycling-context/README.md)
and [programme overview](docs/programme-overview.md) for reproduction instructions
and the remaining qualification limits.

## Documentation

| Goal | Start here |
| --- | --- |
| Run a fixture and inspect its files | [Getting started](docs/getting-started.md) |
| Understand the design, data and scoring | [Benchmark card](docs/benchmark-card.md), [data card](docs/data-card.md), [scorecard](docs/scorecard.md) |
| Qualify models or prepare human calibration | [Qualification Actions](docs/qualification-actions.md), [human-study preparation](docs/human-calibration-preparation.md) |
| Explore 2D, 3D, video and agentic routes | [Research programme](docs/programme-overview.md), [four-stage protocol](docs/four-stage-programme.md), [cycling contexts](docs/cycling-context-programme.md) |
| Check priorities and release evidence | [Conductor index](conductor/index.md), [status](conductor/status.md), [release policy](docs/release-policy.md) |
| Reproduce engineering checks | [Quality engineering](docs/quality-engineering.md), [environment contract](docs/reproducible-environments.md) |
| Review community, security and FAIR controls | [Repository standards](docs/repository-standards.md), [FAIR software](docs/fair-software.md), [security policy](SECURITY.md) |
| Operate maintenance and PR automation | [Maintenance runbook](docs/repository-maintenance.md) |

## Development and verification

Use a focused branch and the [contribution workflow](CONTRIBUTING.md). After
running the tests relevant to your change, run the repository harness:

```bash
uv run --locked --extra dev bash scripts/harness.sh
```

The harness checks tests and coverage, research contracts, deterministic outputs,
rights boundaries and available quality tools. Its log identifies unavailable
optional lanes. Required hosted checks must pass on the final PR commit before
integration; a local result does not close scientific release requirements.

[Quality engineering](docs/quality-engineering.md) covers generated Hypothesis
properties, seeded and coverage-guided SVG fuzzing, mutation analysis, metamorphic
tests and cross-platform replay. The extended assurance workflow retains example
statistics, seeds and reports. [CPU and memory profiling](docs/profiling.md)
measures the public fixture separately from benchmark scores; mutation survivors
and performance-baseline requirements remain visible in the evidence.

## Security

Report suspected vulnerabilities, sealed-data exposure and sensitive rights or
privacy concerns through [SECURITY.md](SECURITY.md), which describes private
reporting, supported versions and disclosure. Keep exploit payloads and private
records out of public issues.

The local fixture renderer runs in process. Source inspection is not an
operating-system sandbox: untrusted model outputs and native application files
require the restricted execution arrangements described in the security policy.

## Contributing and support

Evidence-backed bug reports, scorer challenges, documentation fixes and research
proposals are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and the
[issue chooser](https://github.com/edithatogo/pelican-bench/issues/new/choose).
[SUPPORT.md](SUPPORT.md) routes usage questions and sensitive reports;
[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) applies in project spaces.
[ACCESSIBILITY.md](ACCESSIBILITY.md) describes the delivered surfaces, reporting
routes and assessment limits; the community check does not certify accessibility.
Issue and PR creation currently require collaborator access. If unavailable,
use Q&A in [Discussions](https://github.com/edithatogo/pelican-bench/discussions/categories/q-a)
where your account can participate, as described in the support guide.

Dylan Mordaunt is the accountable maintainer. Ordinary engineering work uses
protected checks and independent agent review for material changes. Benchmark
promotion, rights and sealed-data decisions retain the explicit
[governance](GOVERNANCE.md) requirements. Automatic maintenance does not grant
agents permission to change the scientific benchmark.

## Citation

Use the version-free [CITATION.cff](CITATION.cff) and [CodeMeta](codemeta.json)
for project metadata, and record the exact release or commit used. Release
tooling generates versioned citation metadata from the same
[tag-derived version](docs/python-versioning.md#generated-release-metadata-and-handoff)
as the distribution. Include the benchmark, scorer and run identifiers when
reporting results.
Research-object metadata and outstanding identifier/archive requirements are
recorded in [FAIR software](docs/fair-software.md).

## License

Project code is licensed under [Apache-2.0](LICENSE). Third-party materials retain
their own licences and permissions. The [rights ledger](data/sources/rights-ledger.json)
controls which historical text, images and SVGs may be redistributed; public
visibility alone does not grant that permission.
