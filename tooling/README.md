# Bootstrap integrity

`uv-bootstrap-requirements.txt` pins uv 0.13.15 and the SHA-256 digests of its
18 published wheels, retrieved from the [official PyPI release metadata](https://pypi.org/pypi/uv/0.13.15/json).
uv has no Python package dependencies. The install commands require hashes,
binary wheels and reinstallation; an existing installed copy is not accepted
as evidence that the downloaded bytes match. Pip's
[secure-install guidance](https://pip.pypa.io/en/stable/topics/secure-installs/)
explains the hash and binary requirements.

uv 0.13.15 replaces the affected 0.11.8 resolver. Astral's advisories describe
the [bundled CA trust correction](https://github.com/astral-sh/uv/security/advisories/GHSA-hq85-5cpj-mr62)
and the [entry-point file-write correction](https://github.com/astral-sh/uv/security/advisories/GHSA-4gg8-gxpx-9rph).
Earlier 0.11.8 execution receipts remain historical evidence; they do not qualify
the current bootstrap or establish that the earlier resolver was unaffected.

Linux and macOS CI use the same file. Including a wheel digest permits its
installation; it does not establish application qualification on that platform.
The native clean-clone jobs retain their separate Linux/macOS execution evidence.

The two workflows `local-cpu-canary.yml` and `model-qualification.yml` are frozen
inputs in `benchmark/protocol/v1-study-lock.json`. They retain their original
version-only uv 0.11.8 installer commands; changing them requires a governed
protocol renewal. As of 16 December 2026 both workflows remain active, and the
requested operational hold has not been applied. Their remediation and
qualification remain unresolved pending authorized governance action; execution
must be held until the vulnerable frozen inputs can be renewed. The integrity
contract verifies their exact frozen bytes; the freeze is not a security waiver.
The other 22 uv installer calls across 16 workflows use the patched hash allowlist.

Use [the reviewed bootstrap update procedure](../docs/bootstrap-updates.md) to
prepare the wheel hashes, source inventory, both resolver image references,
deployment version guard and container provenance together. Renovate discovers
this requirements file within an explicitly restricted manager scope and groups
its PyPI/container candidates for review. It cannot accept a proposal or fill in
independent qualification evidence. Automatic merging remains disabled for this
bootstrap group; hosted writer commissioning remains an open requirement.

`BOOTSTRAP_LOCAL.sh` installs the resolver into its own temporary environment,
then synchronizes the project with `--locked` and the Python 3.14 selection. It
does not upgrade pip or fall back to resolving the project through unpinned pip.
The default local-only run preserves the current branch and remotes. An explicit
`PELICANBENCH_APPLY_REMOTE=1` run refuses to rename a branch or replace an existing
origin; select and review those identities before requesting remote application.
Normal project builds, optional external tools and release evidence have their
own contracts; this file does not assert that every build dependency is pinned.
