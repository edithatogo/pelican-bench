# Human-calibration operations

## Preparation and governed collection

Use the [current preparation and return-validation guide](human-calibration-preparation.md)
for the staged exchange, actual artifact bindings and production handoff. The
scoped steward determination is already recorded; recruitment and consent
execution, an approved store, accessibility and empirical calibration remain open.
The guide reconciles the historical protocol's status and workload statements
without changing its governed bytes.

## Adjudication

Original ratings are immutable. The adjudication queue identifies records requiring expert or consensus review without replacing the source observations.

Items enter the queue when:

- open-set labels lack the prespecified modal agreement;
- mean recognition confidence is below the threshold; or
- prompt-aware criterion ratings span the prespecified range.

Each queue item is content-addressed and records only identifiers, counts, agreement and reason. Adjudication outcomes become a separate analysis layer.

## Stopping rules

Human collection can stop only when every prespecified gate passes:

- minimum valid responses for each stage;
- maximum invalid-response fraction;
- maximum recognition Brier score;
- minimum nominal agreement for required open-set fields; and
- minimum repeat consistency for required fields.

Failure of any gate keeps collection or remediation open. Missing reliability metrics fail closed rather than being interpreted as satisfactory.

## Commands

```bash
pelicanbench build-calibration-adjudication \
  --source responses.jsonl \
  --output artifacts/calibration-adjudication.jsonl

pelicanbench evaluate-calibration-stopping \
  --analysis calibration-analysis.json \
  --output artifacts/calibration-stopping.json
```

These tools are E2 operational contracts. Execution of the scoped governance
conditions, recruitment, participant data and empirical reliability remain required
for E3 calibration. Material study changes require re-determination.
