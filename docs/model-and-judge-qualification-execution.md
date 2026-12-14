# Model and judge qualification execution

## Two distinct execution paths

`run_fixture_model_qualification` exercises deterministic persistence, resumption and gate
arithmetic with hard-coded synthetic outcomes. It does not invoke a provider or establish
that a model can produce a valid SVG. Its report explicitly records `synthetic-fixture`,
E2, `production_eligible: false` and `empirical_release_claim_permitted: false`.

`run_model_qualification` invokes the supplied `ModelAdapter` for each selected canary
through the existing benchmark runner. It retains the generated source, render, firewall
decision, trial, scorecard and run manifest. Provider failures and unsafe or quarantined
outputs remain in the denominator. A source can pass XML validation and still fail the
nonblank-render or judge-input gate. This path does not call a semantic judge: it tests
generation and safe-render operation, not calibrated semantic accuracy.

The caller supplies the existing qualification plan, exact task objects, adapter, output
directory, benchmark commit, environment digest and a SHA-256 digest of the adapter's
canonical non-secret configuration. Provider credentials belong in the explicitly named
environment variable, not in configuration artifacts. Echoes of that configured key in
provider errors, successful responses or metadata are redacted before the runner retains
them. Such redaction is marked in successful response metadata.

Operational reports remain E2 technical evidence. Passing a canary does not edit the
model registry, authorize a campaign, establish licence eligibility or promote a model
to an empirical release. Live execution requires the separately authorized provider,
immutable revision, cost and execution configuration.

### Command-line canary

`pelicanbench run-model-qualification` previews the existing nine-cell plan by
default. Supply the selected model, its immutable revision, the configured endpoint,
the benchmark commit and the digest of the actual runtime environment. The model
must have an explicit matching entry in `hf/runtime-profiles.json` (or the file
supplied with `--runtime-profiles`). There is no implicit generic profile fallback.

```sh
pelicanbench run-model-qualification \
  --base-url "$PB_ENDPOINT" --model-id "$PB_MODEL" \
  --model-revision "$PB_REVISION" \
  --benchmark-commit "$(git rev-parse HEAD)" \
  --environment-digest "$PB_ENVIRONMENT_DIGEST" \
  --output artifacts/qualification-reviewed-model
```

Review the request count and maximum generated tokens before adding `--execute`.
For an authenticated endpoint, name the credential variable with
`--api-key-environment PB_PROVIDER_KEY`; do not embed its value in the endpoint.
The command does not infer prices or grant licence, spending or campaign authority.
Preview makes no provider call and does not create an output directory. Executed
technical failures return a nonzero exit status while preserving their receipts.

## Resume and recovery

Both paths bind their output directory to the complete plan and execution identity.
Operational identities additionally bind selected task contents, model and adapter
identity, model revision, configuration digest, benchmark commit, environment and
firewall policy. Changed inputs require a separate directory.

Each completed cell has a hashed receipt. Operational resume verifies that receipt, its
run-manifest digest and all retained run artifacts, then derives the outcome again from
the retained trial and scorecard. Editing qualification flags alone cannot change the
result. Legacy unbound directories and changed or missing artifacts fail closed.

The executor is a bounded single-writer utility. A run directory without a completed
cell receipt is preserved and rejected for explicit recovery; it is never silently
overwritten or reissued to a paid provider. Use the campaign store for coordinated
multi-worker execution.

## Judge evidence and empirical promotion

`evaluate_judge_panel` parses explicit Boolean values and finite probabilities. It reports
agreement thresholds separately from empirical qualification. Its current analysis is
the observed judges' technical gates and mean human-agreement threshold; it does not
claim to calculate family bias, expected ordering or leave-one-family-out stability.
Those analyses and participant evidence remain separate empirical work.

Without a matching verified receipt, generated calibration reports remain E2. The
`require_empirical` option cannot turn synthetic or unverified observations into empirical
qualification. Historical fixture snapshots retain their original E2 wrappers and are
not promoted by the new implementation.

`verify_calibration_receipt(root, receipt_path, expected_receipt_hash=...)` verifies an
`EmpiricalCalibrationReceipt` against an **independently approved digest**. Never derive
that expected digest from an untrusted assessment as a substitute for the human
promotion decision. The receipt binds:

- A calibration version, benchmark release, scorer version and exact judge revisions.
- Existing protocol, rubric, calibration-observation and approval files, including their
  byte lengths and SHA-256 digests.
- The canonical observation hash and a separate explicit human approval of that same
  protocol, rubric, observation file and judge-revision set, with reviewer and time.

All evidence files must resolve inside the specified evidence root. The verifier rejects
changed files, changed observation sets, fixture judge identities and mismatched approval
scope. Verification establishes integrity and scope; substantive study validity remains
the responsibility of the recorded human review. No empirical receipt is supplied by
these fixture tests.

Pass the returned `VerifiedCalibrationReceipt` to the semantic assessment builder or
ensemble and independently to the runner/scorer. Only its digest is carried in semantic
assessments and scorecards; participant evidence is not copied into generated outputs.
E3 requires a matching receipt and non-fixture assessment method. A calibration label,
an unverified receipt object or a fixture method cannot grant E3 status.

For an ensemble, calibrate and approve the exact emitted assessor identity and revision
(`pelicanbench/visual-ensemble` plus its revision digest). Approval of member judges alone
does not approve their aggregate. The ensemble revision binds its members, weights and
calibration version and remains independent of the receipt hash, avoiding a circular
identity commitment.
