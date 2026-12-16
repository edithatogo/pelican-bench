# PelicanCanvas OpenEnv adapter

This image exercises the transport-neutral `reset` / `step` / `state` contract.
It uses the reviewed Linux/amd64 Python 3.14.11 and uv 0.13.15 image digests also
used by `hf/openenv`. Third-party packages come from the root `uv.lock`, exported
with `--locked` and installed with hashes and binary wheels only. The adapter
runs directly from the copied first-party source; it does not perform another
dependency-resolving source installation.

The root project derives distribution versions from Git. Exporting only its
locked third-party requirements does not build or install that project, and the
adapter's imports and operations do not request `pelicanbench.__version__`.
The image therefore needs neither Git history nor an invented package version.
Its receipt identifies the copied source by hashes and records installed
third-party versions; it does not claim an installed PelicanBench distribution
or CLI version.

Build from the repository root:

```bash
docker build --pull --platform linux/amd64 \
  --file envs/pelican-canvas-openenv/Dockerfile --tag pelican-canvas-check .
docker run --rm --network none --read-only --cap-drop ALL \
  --security-opt no-new-privileges --pids-limit 64 --memory 256m --cpus 1 \
  pelican-canvas-check
```

The CI job retains the source commit, build-input hashes, exact local image ID,
image and container inspections, and smoke-test receipt. It runs as a non-root
user and checks reset, a valid edit, atomic rejection of an event handler and
undo. A configured job is not a successful hosted observation; inspect the
current run before claiming image qualification.

This image is not published by CI. It does not qualify native rendering,
OpenEnv network transport or deployment. Those capabilities have their own
runtime and acceptance evidence in [`hf/openenv`](../../hf/openenv/README.md).

## Installed package and version qualification

The separate `installed-wheel` CI job retains complete Git history, installs the
reviewed hash-locked uv bootstrap, and prepares the locked editable runtime and
build backend before building a wheel. It then runs
[`check_installed_wheel.sh`](../../scripts/check_installed_wheel.sh) outside the
checkout and the offline
[`qualify_python_version.py`](../../scripts/qualify_python_version.py) campaign.
Those checks verify actual wheel metadata, the installed API and CLI version,
tagged and development versions, source-distribution rebuilding, and rejection
of a source build with no version provenance. They remain required alongside
the container's narrower adapter smoke.
