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
