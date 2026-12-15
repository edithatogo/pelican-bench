---
pretty_name: PelicanBench
task_categories:
- text-to-image
- other
language:
- en
license: apache-2.0
configs:
- config_name: public-tasks
  data_files:
  - split: train
    path: data/public-tasks.jsonl
---

# PelicanBench dataset

This development snapshot contains the public PelicanBench task definitions and
their versioned JSON schemas. It is an engineering artifact at **E2
(fixture-verified)**. It contains no model rankings, empirical scores, human
annotations, participant responses, hidden challenge tasks or historical artwork.

The `public-tasks` configuration exposes the existing public heritage and
compositional prompts. The `train` split is a Hub file convention; it does not
designate training data or authorise training against the benchmark. Public
prompts are contamination-prone and must be reported separately from prospective
held-out evaluation.

## Contents and provenance

- `data/public-tasks.jsonl`: verbatim public task definitions; every row must have
  `public: true` and a unique task identity.
- `schemas/`: task, scorecard and run-manifest contracts. Including a schema does
  not imply that empirical records have been collected.
- `publication-manifest.json`: exact GitHub source commit, file sizes and SHA-256
  hashes. Each upload is checked by reading the bytes back from its immutable Hub
  commit.
- `LICENSE`: the first-party Apache-2.0 licence.

Use the immutable Hub commit from the publication receipt when reproducing this
snapshot. Re-publication cannot overwrite a previously addressed commit.

## Use and limitations

Source code and evidence definitions are maintained in
[edithatogo/pelican-bench](https://github.com/edithatogo/pelican-bench).
The [explorer](https://huggingface.co/spaces/edithatogo/pelican-bench-explorer)
inspects locally selected result files without uploading them. Canonical SVG
scoring runs in the Python package; it is not a semantic or human-calibrated
judgement. No scientifically qualified benchmark release is claimed here.
