# Security policy

## Report a vulnerability

Use [GitHub private vulnerability reporting](https://github.com/edithatogo/pelican-bench/security/advisories/new).
Include the affected commit or version, reproduction steps, expected and observed
behaviour, and impact. Remove credentials, personal data and sealed challenge
content. Share a minimal reproducer privately; never place an executable malicious
SVG or active exploit in a public issue.

If the private reporting form is unavailable, request a private contact route
through [Q&A](https://github.com/edithatogo/pelican-bench/discussions/categories/q-a)
where your account can participate, or through an issue if you have collaborator
access. Include only the contact request. Withhold vulnerability details until a
private channel is established. Rights and privacy disclosures may use the same
route.

## Supported versions and response

Security fixes target the current development branch and latest maintained alpha.
Older experimental snapshots do not receive guaranteed backports. Stable-release
support will be stated with each stable release; the current project is a research
alpha.

The maintainer aims to acknowledge a private report within seven calendar days,
then agree on triage, remediation and disclosure timing with the reporter. This is
a response target for a sole-maintainer project, not a service-level guarantee.

## Threat model and execution boundaries

The threat model includes XML entity expansion, scripts, foreign objects,
external references, CSS and filter URLs, path-complexity denial of service,
metadata prompt injection, judge-targeting text, unsafe model repository code and
sealed-task disclosure. Source inspection rejects prohibited constructs and
enforces resource bounds. The local fixture runner calls CairoSVG in process;
installing the Python package does not create a container or a security boundary.

Use an isolated, restricted execution environment for untrusted model outputs and
native application qualification, following the applicable
[execution profile](docs/reproducible-environments.md). Record the actual renderer
and runtime identity. Treat submitted code, SVGs, model outputs, archives and
agent instructions as untrusted data. Do not execute downloaded model repository
code or disclose sealed tasks merely to make a qualification check pass.

## Maintenance and disclosure evidence

Dependency review, the locked-environment audit, privacy/secret checks and
OpenSSF Scorecard provide distinct signals. Their reports do not establish that
all vulnerabilities have been found. Review their actual run results and the
[repository standards assessment](docs/repository-standards.md).
Release checksums, SBOMs and provenance are described in the
[release policy](docs/release-policy.md); an attestation is claimed only when an
actual release has produced and verified it.
