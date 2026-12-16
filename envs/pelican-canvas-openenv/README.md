# PelicanCanvas OpenEnv adapter

The image is intentionally not released until CI resolves and records a real base-image digest. The Python contract is usable locally; network transport and deployment remain optional adapter layers.

## Prepare the optional image

Use Python 3.14 and the reviewed `uv==0.11.8` from the repository root. The image
installs an already identified wheel and hash-locked runtime requirements. It
does not build an unversioned source copy after discarding Git history.

```bash
mkdir -p artifacts
mkdir artifacts/canvas-image
uv build --wheel --out-dir artifacts/canvas-image
uv export --locked --no-dev --no-emit-project --format requirements.txt \
  --output-file artifacts/canvas-image/runtime-requirements.txt
bash scripts/check_installed_wheel.sh artifacts/canvas-image/*.whl
```

Choose a fresh output directory for each build; the recipe requires exactly one
wheel. Then use the Dockerfile with an explicitly resolved immutable Python 3.14
base. The base must supply native libraries required by the selected runtime,
including Cairo for rendering. Retain its digest and actual container execution
before claiming image qualification. The wheel test alone does not establish
container or deployment acceptance.

The maintained network transport, locked runtime and deployment preparation live
under [hf/openenv](../../hf/openenv/README.md). This transport-neutral example
keeps its existing local reset/step contract and does not publish an image.
