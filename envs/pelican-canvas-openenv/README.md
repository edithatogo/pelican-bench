# PelicanCanvas OpenEnv adapter

This image exercises the transport-neutral `reset` / `step` / `state` contract.
It uses the reviewed Linux/amd64 Python 3.14.11 and uv 0.11.8 image digests also
used by `hf/openenv`. Third-party packages come from the root `uv.lock`, exported
with `--locked` and installed with hashes and binary wheels only. The adapter
runs directly from the copied first-party source; it does not perform another
dependency-resolving source installation.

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
