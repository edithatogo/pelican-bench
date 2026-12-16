# Bootstrap integrity

`uv-bootstrap-requirements.txt` pins uv 0.11.8 and the SHA-256 digests of its
18 published wheels, retrieved from the [official PyPI release metadata](https://pypi.org/pypi/uv/0.11.8/json).
uv has no Python package dependencies. The install commands require hashes,
binary wheels and reinstallation; an existing installed copy is not accepted
as evidence that the downloaded bytes match. Pip's
[secure-install guidance](https://pip.pypa.io/en/stable/topics/secure-installs/)
explains the hash and binary requirements.

Linux and macOS CI use the same file. Including a wheel digest permits its
installation; it does not establish application qualification on that platform.
The native clean-clone jobs retain their separate Linux/macOS execution evidence.

The two workflows `local-cpu-canary.yml` and `model-qualification.yml` are frozen
inputs in `benchmark/protocol/v1-study-lock.json`. They retain their original
version-only uv installer commands; changing them requires a governed protocol
renewal. The integrity contract verifies their exact frozen bytes. This exception
does not apply to the other 22 uv installer calls across 16 workflows.

Update this file, the uv container digest and the corresponding provenance in
one reviewed change. Check the release's dependency metadata and every admitted
wheel hash, run the offline tampering tests and inspect actual hosted installation
on both CI platforms. The current Renovate allowlist does not commission a
second updater for this file; updates require review.

`BOOTSTRAP_LOCAL.sh` installs the resolver into its own temporary environment,
then synchronizes the project with `--locked` and the Python 3.14 selection. It
does not upgrade pip or fall back to resolving the project through unpinned pip.
The default local-only run preserves the current branch and remotes. An explicit
`PELICANBENCH_APPLY_REMOTE=1` run refuses to rename a branch or replace an existing
origin; select and review those identities before requesting remote application.
Normal project builds, optional external tools and release evidence have their
own contracts; this file does not assert that every build dependency is pinned.
