# Reviewed bootstrap updates

The resolver bootstrap has several coupled identities: a PyPI version and wheel
hash allowlist, two digest-pinned resolver container stages, a deployment version
guard and the container provenance record. Update them together so a dependency
bot cannot leave a partly updated installer accepted by the repository harness.

## Discovery and ownership

Renovate remains the intended dependency-update owner. Its `pip_requirements`
manager is restricted to `tooling/uv-bootstrap-requirements.txt`. Historical
requirements snapshots are evidence and are outside that manager's update scope.
PyPI `uv` and `ghcr.io/astral-sh/uv` candidates are grouped for review; automatic
merge is disabled for that group. The normal release-age policy and protected
checks still apply. A grouping rule does not generate the deployment guard or
verify source metadata.

The official [pip requirements manager](https://docs.renovatebot.com/modules/manager/pip_requirements/)
supports version discovery and requirement hashes. The repository's additional
proposal and consistency checks account for its cross-file bootstrap contract.
The [Renovate configuration reference](https://docs.renovatebot.com/configuration-options/)
defines manager-scoped file restrictions and package-rule matching.

## Retain release metadata before preparing a proposal

Select an explicit release version and retain the raw official responses:

1. Fetch `https://pypi.org/pypi/uv/VERSION/json` over verified TLS. Review the
   package identity, version, dependencies, wheel filenames, yanked status and
   SHA-256 digests. The resolver's bootstrap admits binary wheels only and no
   package dependencies.
2. Fetch the `ghcr.io/astral-sh/uv:VERSION` index and select its Linux/amd64 image.
   Retain the selected manifest, verifying its response bytes against the digest
   in the index, then retain the configuration and verify its digest against the
   manifest. Check the configuration's operating system and architecture.
3. Record URLs, retrieval time, byte counts and digests in a separate receipt.
   Retain the tag index as the release-to-platform link. Review upstream changes
   and advisories, and have an independent agent inspect the actual evidence.

The offline helper checks internal identities and byte consistency. It cannot
authenticate where an input file came from or establish that a wheel or image is
safe. A fabricated metadata document can be internally consistent. Official
retrieval, independent review, actual installation and receiving checks remain
necessary.

## Generate a proposal

Run from the repository with explicit metadata files and a new output directory
outside the checkout. The current release is shown as an example; select the
candidate version and its verified platform digest for an actual update.

```bash
python scripts/refresh_uv_bootstrap.py \
  --root . \
  --version 0.13.15 \
  --observed-date 2026-12-16 \
  --pypi-json /path/to/uv-metadata/pypi.json \
  --manifest-json /path/to/uv-metadata/manifest.json \
  --config-json /path/to/uv-metadata/config.json \
  --manifest-digest sha256:ab9d52c317b0d865ba3b5a267641157938b68aa057ac775dc952d40bd3ecd9d5 \
  --output /path/to/uv-bootstrap-proposal
```

The command produces `proposal.json` and `update.patch`. It performs no network
requests, installation, repository writes or GitHub mutations. Inputs are bounded
regular files; symlink traversal and ambiguous metadata are rejected. Existing
output directories are refused so an earlier proposal cannot become mixed with
new evidence. Use absolute metadata and output paths without `..` components;
the output parent must already exist. The receipt binds original source bytes
and proposed replacements.

Review all proposed changes and original hashes before applying the patch on an
isolated branch. If source bytes or the intended release change, regenerate the
proposal. Preserve the source receipt alongside its independent review. Neither
a successful helper exit nor a matching hash is an approval to merge.

## Qualify and receive

Run the focused bootstrap and maintenance configuration tests, then the complete
`bash scripts/harness.sh`. Inspect actual protected checks at the reviewed PR
head, merge through the repository rules and verify receiving-main execution.
For an actual version/image change, also qualify installation on the supported
Linux and macOS runners, deployment preparation and both container paths. Keep
the actual runtime, source tree and retained artifacts bound to their receipts.

The current cross-file contract must continue to reject requirements-only,
container-only, missing-hash and stale-provenance changes. Preserve the flags
`--require-hashes --only-binary=:all: --no-deps --force-reinstall` and the explicit
PyPI source in installer commands. Do not rewrite project locks merely to make a
bootstrap update pass.

## Remaining acceptance requirements

This mechanism prepares engineering candidates. Actual hosted Renovate discovery,
candidate generation, current leaf/npm vulnerability intake and one commissioned
security-update writer per scope still need their own observations. Dependabot's
security-update settings and repository protections remain unchanged.

The two qualification workflows frozen in the r10 study lock retain their exact
bytes and outstanding [bootstrap remediation](bootstrap-security-remediation-2026-12-16.md).
This helper does not disable them, modify their protocol or authorize model runs.
No release, deposit, FAIR acceptance, performance budget or Conductor phase is
completed by creating an update proposal.
