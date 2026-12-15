# Offline security qualification handoff

## Current state

Offline AI security is **not qualified for PelicanBench**. This handoff replaces
the obsolete automatic caller proposed in [PR #190](https://github.com/edithatogo/pelican-bench/pull/190)
with a concrete execution boundary. Closing that draft does not complete T17,
register a runner, approve an image, or grant release authority.
The remaining operational work belongs to existing
[T17](https://github.com/edithatogo/pelican-bench/issues/117) and its
[P3 hardening issue](https://github.com/edithatogo/pelican-bench/issues/116);
these remain open until their evidence requirements are met.

The audited PR head is `52c507bf4b2a94f8b75e96832159579d30768b30`.
Its [consumer run](https://github.com/edithatogo/pelican-bench/actions/runs/43000184122)
was cancelled. The proposal would enqueue both pull requests and pushes on
`self-hosted`, `linux`, `x64`, `ai-security-offline` runners. No successful
PelicanBench execution or eligible-runner receipt has been supplied. This is an
evidence gap; it does not establish that no eligible runner exists.

## Provider contract reviewed

The draft pins the reusable workflow at
[`36362fa872e4ce747266a6e795fcefa3dd343f67`](https://github.com/edithatogo/repository-standards/blob/36362fa872e4ce747266a6e795fcefa3dd343f67/.github/workflows/reusable-ai-sec-pipeline.yml).
The current provider was inspected at immutable revision
[`fb0f98ee3e5a05b8f0f762d72712c2d485f1acdd`](https://github.com/edithatogo/repository-standards/blob/fb0f98ee3e5a05b8f0f762d72712c2d485f1acdd/.github/workflows/reusable-ai-sec-pipeline.yml).
This read does not adopt a new consumer pin.

The current reusable workflow still requires a prepared self-hosted runner for
general consumers. Its hosted `qualify_archive` route is explicitly restricted
to AegisWorkBench. PelicanBench must not set that flag or broaden the provider's
repository guard. The provider's separate
[hosted image qualification workflow](https://github.com/edithatogo/repository-standards/blob/fb0f98ee3e5a05b8f0f762d72712c2d485f1acdd/.github/workflows/offline-image-qualification.yml)
is not a reusable consumer workflow. It produces image-control evidence, with
runner registration, application adapters and release qualification still false.

The provider's
[provisioning instructions](https://github.com/edithatogo/repository-standards/blob/fb0f98ee3e5a05b8f0f762d72712c2d485f1acdd/security/offline-ai/provision/README.md)
and [source selector](https://github.com/edithatogo/repository-standards/blob/fb0f98ee3e5a05b8f0f762d72712c2d485f1acdd/security/offline-ai/provision/select_policy.py)
remain authoritative. The selector rejects a dirty checkout, an invalid policy
ancestry, and changes beyond its permitted pin-only receiver update. An arbitrary
current checkout is not a substitute for the selected immutable producer.

## Required execution and evidence

1. **Select the receiving contract.** Review and freeze the intended reusable
   workflow revision, its selected policy revision and the target PelicanBench
   commit. Use the provider's source-selection rules. Do not infer acceptance of
   a newer consumer pin from unrelated passing provider checks.
2. **Establish runner eligibility.** Record the actual isolated Linux x64 host,
   approved registration and repository access, local Docker endpoint, enforced
   resource limits, and the required runner labels. Keep unrelated workloads and
   credentials outside the scanner's access. Runner inventory must be established
   from the administering service or a custodian receipt.
3. **Prepare and test the actual image.** Follow the selected producer's pinned
   runtime and asset requirements. Its helper separates online preparation from
   offline image construction and controls. Retain the tested image digest,
   asset manifest, source revision, tool versions, all eight image-control results,
   SBOM, vulnerability database provenance and reviewed vulnerability result.
   Evidence for another host or rebuilt image does not qualify these bytes.
4. **Qualify the PelicanBench consumer.** Run the selected scanner against the
   exact consumer commit and verify the relevant Python, Rust and JavaScript
   coverage. Demonstrate failure for absent or mismatched image/asset inputs,
   unsafe configuration, and known positive/negative fixtures. Preserve offline
   execution, non-root read-only mounts, no capabilities, no new privileges,
   immutable image selection and bounded resources from the receiving contract.
5. **Review the receipt before activation.** Bind the workflow run, consumer and
   policy commits, image digest and manifest hashes to the observed outcomes and
   reviewer decision. Unresolved findings, unsupported language coverage, missing
   controls or missing custody evidence keep activation blocked. Do not substitute
   a boolean dispatch input, an unrelated success, or a severity waiver for this
   evidence.
6. **Introduce a manual caller first.** After the preceding gates are met, add one
   SHA-pinned, read-only `workflow_dispatch` caller using the eligible runner and
   the reviewed contract. Qualify its exact head before considering automatic PR
   or push triggers. Keep branch-required checks independent of unavailable
   infrastructure until this consumer execution is demonstrated.

The completion pass deliberately adds no queued self-hosted jobs, scanner
credentials, runner registrations, or duplicate provider implementation.
Existing privacy, dependency audit and adversarial tests continue to enforce
their own stated scope. They do not become offline-scanner qualification or
independent reproduction evidence.
