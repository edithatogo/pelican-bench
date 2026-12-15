# Run SVG qualification through GitHub Actions

The **SVG model qualification** workflow runs a retained readiness check on pull
requests and relevant changes to main. Its job summary lists each registered model,
the nine planned requests, the configured output-token bound and each missing
execution prerequisite. A successful readiness job means the report was produced;
inspect `ready` and `executed_cells` before interpreting it as model evidence.

The workflow uses standard Ubuntu Actions runners and the reviewed Python lock.
It records the actual checkout, protocol verification, installed packages, native
Cairo and runtime hash. Pull-request runs receive neither provider configuration
nor provider credentials. Pushes to main still perform preparation only.

## Existing execution route

Use **Actions → SVG model qualification → Run workflow** on main to repeat the
report. Leave **execute** disabled to perform no provider calls. The optional
model ID selects one of the exact registered candidates; omitting it reports all
candidates. This workflow does not change the model panel.

For an actual nine-task canary, configure the selected provider and model before
enabling **execute**. The Actions repository variable `PB_CANARY_CONFIG` contains
non-secret JSON configuration; `PB_PROVIDER_KEY` is the dedicated Actions secret
when the endpoint requires a credential. `PB_CANARY_RUNTIME_PROFILES`, if supplied,
names the reviewed runtime-profile JSON file in the checkout. Credential values
must never appear in the configuration, endpoint, repository files or artifacts.

Each model configuration names its endpoint, immutable revision and credential
environment-variable name. It references reviewed terms, current price and scoped
execution-authorization records by relative path, exact bytes and SHA-256. The
readiness report supplies the proposed execution scope hash for that authorization.
Use the non-secret repository variable `PB_CANARY_AUTHORIZATIONS`, a JSON mapping
of the exact model ID to its approved authorization record, for that second pass.
Actions writes and binds it under ignored artifacts. Do not commit an authorization
that contains the current source scope hash: doing so changes the source commit
and invalidates that very authorization. Supply only one authorization source per
model. If the source or observed runtime changes, review the new reported scope.
The workflow measures its own environment instead of inventing a runtime identity.
Missing, stale, mismatched or incomplete prerequisites keep the run blocked.

The configured runtime profile determines the maximum output tokens. With a
12,000-token profile, nine requests permit at most 108,000 generated tokens; that
example is not a profile selected for every candidate. Input-token cost assumptions
and price validity are explicit. The readiness calculation is an estimate and an
authorization check, not a provider-enforced monetary limit. Apply the provider's
own account/project cap where required. No full campaign is started by this workflow.

Only a manual dispatch on main with **execute** enabled and one ready model may
call the existing executor. Its artifacts retain the same actual attempts,
failures, output bytes and receipts as the local command. Timeout or failure does
not delete partial evidence. A new Actions job has a fresh output directory; it
does not claim to resume a previous job's artifacts automatically.

## Why Actions may still report a missing model connection

Actions supplies the machine on which the benchmark runs. A model connection can
be a separately configured compatible API or a qualified runtime made available
to that runner. The historical GitHub Models API cannot provide that connection:
GitHub's [current documentation](https://docs.github.com/en/github-models) and
[retirement notice](https://blog.github.com/changelog/2026-07-30-github-models-is-now-retired/)
state that the service, including inference and its model catalogue, retired on
30 July 2026. This was checked on 15 December 2026.

The report distinguishes absent profiles from absent endpoints, revisions,
credentials, terms, prices or authorization. It never replaces a missing candidate
with a convenient model or treats a fixture replay as a provider execution.

## Local equivalent

```bash
pelicanbench model-qualification-readiness \
  --root . \
  --checked-on 2026-12-15 \
  --output artifacts/model-readiness.json
```

This example deliberately supplies no provider configuration. It produces the
blocked readiness inventory without contacting a provider. Supply a non-secret
JSON file with `--configuration` to assess a concrete proposed runtime. The output
remains E2 engineering evidence and never authorizes human collection or empirical
release claims.
