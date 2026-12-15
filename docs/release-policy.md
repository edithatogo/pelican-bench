# Release and score-compatibility policy

Packages and APIs use semantic versioning. Benchmark datasets use calendar-labelled releases such as `PB-2026.08` and immutable Hub and Git tags.

## Change classes

- **Editorial:** documentation only; scores unaffected.
- **Compatible:** a bug fix demonstrably preserving score distributions within a declared tolerance.
- **Bridge-required:** a scorer, ontology, rendering, judge or task change that may alter ranks or thresholds.
- **Breaking:** a changed construct, critical gate, protected task distribution or result schema.

Bridge-required and breaking changes publish old and new paired results on a frozen bridge set, distribution-drift analysis, human-alignment evidence where relevant, migration notes and an explicit decision record. Historical results are never silently recalculated under a new scorer.

## Evidence profiles

- `v0.2-alpha` requires E2 fixture-verified evidence for the measurement-validity claims listed in `benchmark/assurance-case.json`.
- `v0.3-alpha` additionally requires E2 evidence for the first-party ecosystem registry, model qualification gates, publication hand-offs and privacy-minimised human-rating exchange.
- `v0.4-alpha` additionally requires E2 evidence for the committed candidate benchmark, empirical prompt bridge, deterministic model and judge qualification plans, staged human-calibration state machine and repository-native quality gates.
- `v1.0` requires E3 empirical calibration, closure of all five release blockers and an independent reproduction.
- E4 and E5 are reserved for independent reproduction and sustained operational hardening. They are not inferred from CI configuration alone.

## Release artifacts

A release contains:

- source, task, ontology and schema bundles;
- the public task-set commitment and scorer version;
- fixture and bridge-test outputs;
- the benchmark assurance result and release-blocker state;
- a dependency-aware SPDX SBOM;
- a content-addressed release manifest;
- W3C PROV and RO-Crate research-object metadata where applicable;
- exact container and build metadata;
- clean-clone verification evidence;
- benchmark, data and scorer cards;
- citation metadata and SHA-256 checksums;
- signed GitHub attestations when the remote release workflow is available.

The local packaging command additionally produces deterministic source and full-history
archives, a portable Git bundle, publication bundle, repository-standards verification
receipt, aggregate QA receipt and top-level `SHA256SUMS`. Local packaging does not imply
that GitHub, Hugging Face, OSF, Substack or arXiv received the release.

Sealed task bytes remain outside public artifacts until retirement. A release workflow or attestation file is only implementation evidence. It becomes operational evidence after the workflow has run successfully against the published commit and tag.

## Immutable GitHub publication

The workflow accepts version-tag pushes in the canonical repository. It verifies
that the tag and checkout resolve to the same commit and that the commit belongs
to the observed default-branch history. Before installing dependencies, it checks
equivalent versions in `pyproject.toml`, the literal runtime `__version__`,
`CITATION.cff`, CodeMeta and the tag. CFF retains its JSON serialization, which is
valid YAML and lets this privileged check run without installed packages.

Build, tests, clean-clone verification and packaging run with read-only repository
permissions. A separate clean publication job consumes the dependent build's
same-run artifact ID. It fails on a native download-digest mismatch, verifies the
source/run-bound complete file inventory and both checksum manifests, and only
then creates attestations and publishes. Downloaded data remains outside the
trusted source checkout; the publication helpers run with `python3 -I -S` and
install no project dependencies. Per-tag serialization lets an active publication
finish before another attempt starts.

The current 0.4 package/citation metadata disagrees with the existing
`v0.6.0-alpha.1` tag. The new guard rejects that combination; it does not rewrite
either historical tags or frozen evidence. A version-authority migration must
reconcile all emitted metadata. Future major-version support also requires an
explicit evidence-profile mapping: the existing workflow selects `v1.0` for
`v1.*` and `v0.4-alpha` otherwise. Do not treat that fallback as authorization for
an undefined future release family.

The tagged release workflow publishes through `scripts/publish_github_release.py`.
Its default is a read-only preview; the release workflow explicitly enables writes.
Before writing, the publisher validates the full local asset inventory, rejects
duplicate basenames (including case-only collisions), and compares any existing
remote assets by byte length and SHA-256. An existing different asset stops the
operation. An identical asset is reused, and only missing assets are uploaded.
Uploads never use `--clobber`. A concurrent upload of the same name therefore
fails instead of replacing bytes. Creating a release requires the Git tag to
exist, and the publisher verifies every intended asset again after publication.
Failures retain a receipt without claiming verified publication.

Release asset selection includes only top-level files from `dist` and
`dist/complete-release`; nested evidence files retain their paths inside the
deterministic `pelican-bench-<version>-complete-release.zip`. This archive includes
the complete package's `SHA256SUMS`, whose file inventory and digests are checked
before archiving, so nested evidence and publication bundles can be verified
after extraction. Nested checksum manifests are themselves covered by the outer
manifest, and archive version prefixes must be safe single path components.
`PYTHON_DISTRIBUTION_SHA256SUMS` covers the
top-level distributions, manifests and complete archive, excluding its own bytes.
These local packaging and publisher tests establish E2 implementation evidence.
They do not establish that a release was published or independently reproduced.
