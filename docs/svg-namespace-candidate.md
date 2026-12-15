# Proposed SVG namespace diagnostic

The r10 canary at source `c8003b8` produced two source-accepted documents with
the namespace
`http://www.w3.org/23/2000/svg`. The frozen source inspector removes namespaces
when checking local element names, so these documents passed its source gate.
The canonical renderer rejected their root names. The original execution retains
both observations; its source-valid rate is not rewritten.

The [W3C SVG document structure specification](https://www.w3.org/TR/SVG/struct.html)
defines the SVG namespace as `http://www.w3.org/2000/svg`. Namespace prefixes do
not change that identity. The standalone `audit_svg_namespaces` function checks
explicit element namespaces for the benchmark's restricted standalone SVG profile.
It uses bounded streaming parsing, rejects DTD/entity input, limits depth and
element count, and caps reported findings. Input bytes are never repaired.

This is a proposed diagnostic, separate from `inspect_svg`, rendering, scoring,
the qualification executor and the current protocol lock. It also flags missing
namespaces even where the existing renderer tolerates them. Standard foreign
extension content is outside this restricted candidate profile. Attribute schemas,
renderability, semantics and security require their separate checks: a script in
the correct SVG namespace can pass this diagnostic and still be unsafe.

The observation came from a declared public canary after execution. Promotion to
a normative gate requires an explicit reviewed compatibility bridge, contamination
assessment, protocol amendment and human promotion decision. No old score or
qualification result may be relabelled. The diagnostic cannot grant validity,
judge eligibility, scientific acceptance or model-panel admission.

## Retrospective compatibility review — 15 December 2026

`scripts/verify_svg_namespace_compatibility.py` compares the unchanged source gate,
canonical renderer and candidate diagnostic using an explicit, hashed plan at
`benchmark/qualification/t06-namespace-compatibility-plan.json`. Its public scope
contains every top-level SVG in the ordinary SVG fixture directory, adversarial
fixture directory and six-artifact licensed-history directory: thirteen files.
It also contains eight enumerated synthetic namespace and security boundaries.
The runner rejects inventory drift, content drift and symlinks, permits exactly
six bound source/protocol paths, and checks bound
source/protocol and input hashes before and after execution. It does not access
repair-study assets, participant data or sealed challenge tasks. Output is restricted
to a new JSON file beneath repository evidence or artifacts; existing files and
symlinked paths are rejected before comparison and exclusive creation prevents
replacement. Fifteen adversarial runner contracts supplement the seventeen
existing namespace tests.

The actual Python 3.14 execution retained every result in
`benchmark/evidence/all-tracks-2026-12-15/t06/namespace-compatibility-final.json`.
Eleven of the thirteen public files pass the existing source gate; none of those
would gain a namespace rejection. The embedded raster adversary and the animated
historical SVG remain rejected by the original source gate despite matching SVG
namespaces. Namespace identity therefore cannot stand in for security or the
static-profile contract.

| Synthetic boundary | Existing source gate | Existing canonical render | Candidate namespace result |
|---|---|---|---|
| Default namespace | Accept | Rendered | Match |
| Equivalent prefixed namespace | Accept | Rendered | Match |
| Missing namespace | Accept | Rendered | Mismatch |
| Namespace reset on a child group | Accept | Rendered | Mismatch |
| Foreign namespace on a child | Accept | Rendered | Mismatch |
| The observed misspelling | Accept | Failed | Mismatch |
| HTTPS namespace spelling | Accept | Failed | Mismatch |
| Script in the correct namespace | Reject | Not attempted | Match |

This is a compatibility description, with no accuracy estimate or eligibility
decision. In particular, the missing/foreign namespace cases show that adopting
the candidate would reject some documents the current renderer accepts. The
thirteen-file result cannot establish compatibility for all valid SVG extensions.
Foreign extension content remains outside this candidate's restricted profile.

### Contamination and adoption boundary

The proposal was written after the declared public r10 canary exposed malformed
namespaces. The existing fixtures, licensed historical SVGs and synthetic cases
are public development material. They are not a held-out evaluation, and the
canary that motivated the proposal cannot become independent validation of it.
The original six canary-artifact diagnostics and nine-cell execution receipt stay
unchanged; this review does not rerun or reclassify those outcomes.

Any proposed adoption must preserve those historical results under their original
protocol, define the intended restricted-profile compatibility break, document a
prospective bridge on separately governed inputs, and receive explicit human
promotion and a protocol amendment before scoring or qualification uses it.
No such adoption, amendment, model call or scientific promotion is performed here.
