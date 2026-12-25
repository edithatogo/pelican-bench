# WP02: adjusted Pelicanmaxxing index — 22 December 2026

## Estimand and compatibility

This is a segregated, advisory finite-panel analysis. It is not a change to
the frozen marginal statistic, normative scorer or the existing crossed REML
candidate. The previous qualification's nested relation control establishes a
material bias in the marginal residual. We compare both statistics on the
same synthetic scores and retain the original result.

For a fixed model, outcome, task panel, condition, wave and aggregation rule,
let m(a,o) be the mean score in an animal/object cell within a declared prompt
and complete block. The target animal A and object O have contrast

    m(A,O) - mean_{o != O} m(A,o)
           - mean_{a != A} m(a,O)
           + mean_{a != A,o != O} m(a,o).

The comparator populations are explicit and are not chosen using the outcomes.
All animals/objects in each comparator mean have equal weights. The sensitivity
contrast restricts the other objects to those having the same interface AND
relation as O. Average the prompt contrasts equally within each block, then
average the complete block contrasts equally. Within each cell, artifacts
receive equal weight. The coefficient weights sum to zero within animal and
object margins, cancelling arbitrary additive animal, object, nested-interface
and nested-relation effects. The within-interface/relation sensitivity also
cancels animal-by-interface and animal-by-relation terms when constant within
that interface/relation. The primary contrast can intentionally include those
interactions. Neither contrast isolates a target effect if comparator cells
themselves have nonadditive effects: it measures the specified relative
advantage. The units are score differences on the original scale, with possible
range [-2,2], not a normalized score or a marginal residual. No clipping or
conversion of the old statistic is justified.

## Input and execution contract

The new standard-library-only script accepts a JSON plan (schema
pelicanbench.t09-adjusted-index-input.v1) and JSON score mapping. Plan keys:

- context: exactly model_id, outcome_id, task_panel, condition_id, wave_id,
  aggregation_id. Analyze separate contexts separately.
- target: [animal, mobile_object]; animals, prompts, blocks: distinct lists.
- objects: mapping from each object to [interface_class, relation].
- artifacts: map each unique planned artifact ID to
  [block_id, prompt_id, animal, mobile_object].
- independent_blocks_assumed: explicit Boolean, not proof of independence.

Each planned block must contain every declared prompt/animal/object cell.
Different planned counts per cell are allowed; additional actual artifacts,
duplicate JSON keys, invalid identifiers, invalid/nonfinite or Boolean scores
reject. Supply exactly one externally aggregated score per artifact (not one
per repeated rating). Null and absent scores are separately counted; either
withholds the point estimates. Zero is a score only if the approved upstream
outcome definition supplies zero; no imputation, complete-case renormalization
or pooling across contexts. The plan must be frozen and verified against an
admitted allocation by the upstream study process; this advisory API does not
authenticate its provenance or enforce physical artifact deduplication across
distinct IDs. No real outcomes were used here.

For uncertainty, the script resamples entire complete blocks using the same
seed across both contrasts, and reports an unqualified descriptive percentile
interval and block-level standard error only when independence is explicitly
assumed, at least eight complete blocks exist, and observed dispersion and
bootstrap endpoints are nondegenerate. Eight is an advisory computational
guard, not a scientific acceptance threshold. The three planned repeat waves
cannot qualify this inference. Shared scenarios, judges and artifacts cannot
be treated as independent block replicates merely by declaration. Finite-sample
calibration and crossed-model inference remain separate work; no claim of
coverage or empirical release eligibility is made.

Run from a checkout, with existing runtime:

    python scripts/t09_adjusted_index.py --plan plan.json --scores scores.json \
      --output new-report.json

The CLI creates a new file exclusively, binds canonical JSON plan and score
hashes and source bytes, exits nonzero for incomplete outcomes and does not
infer empirical authority from execution. Input files are bounded to 8 MiB,
artifact inventory to 8,192, blocks to 64 and bootstrap draws to 1,999.

## Observed verification

Isolated Python 3.13.5. The frozen statistics.py was copied exactly from the
existing head, verified against blob 13c54721983596ec2101aa94a47fa957d6c186ec
(SHA-256 30bd67de61bb6caa384f6fdfb2222747b66e5a2fb029debdd2578eab36148f6d).
The initial missing implementation failed collection; the final 21 focused
tests passed with warnings treated as errors. The historical 24-artifact
nested-relation fixture was re-executed using the actual frozen function with
100 bootstraps and seed 1. Results: old -0.2 with a degenerate interval, adjusted
and restricted contrasts zero, no adjusted interval. Additional controls
recover +/-0.2 target increments, demonstrate an animal-by-interface effect,
maintain equal weights under imbalance, reject malformed/incomplete input and
support the 192-artifact per-model prospective shape without implying that it
has been empirically evaluated.

| Control | Frozen | Adjusted | Restricted |
| --- | ---: | ---: | ---: |
| Historical nested relation | -0.200 | 0.000 | 0.000 |
| Additive nested relation | -0.200 | 0.000 | 0.000 |
| Positive target increment | -0.075 | 0.200 | 0.200 |
| Negative target increment | -0.250 | -0.200 | -0.200 |
| Animal-by-interface | -0.125 | 0.100 | 0.000 |
| Unequal planned target counts | -0.125 | 0.150 | 0.150 |

A separate development-only plan declared 200 outer draws each for eight and
twenty independent complete blocks, 399 bootstrap draws, truth 0.05 and
independent uniform [-0.1,0.1] target-block deviations. Outer seed base 721000000,
setting stride 10000, bootstrap offset 1000000; all 400 outcomes retained.
These are new development seeds, not the prior acceptance simulation.
All 400 intervals available; 180/200 and 189/200 cover respectively. Retain
90.0% and 94.5% coverage at nominal 95%, no tuning or threshold change.
Final formatting-only replay reproduces all 400 records byte-identically.
The execution receipt and journal hashes are in
[development receipt](../../../benchmark/evidence/advisory/t09/wp02-adjusted-index-development.json).
The raw journal, plan, runner, logs, CLI fixture and exact reference copy
are retained in the separately delivered owner evidence package.

## Promotion and receiving gates

Compatibility class is bridge-required (the estimand and sometimes sign differ
from the old marginal statistic). Before normative adoption, independently
review the estimand, comparator and aggregation choices, confirm the intended
frozen-panel linkage, evaluate interval coverage with genuinely independent
units or a qualified crossed covariance analysis, and obtain paired results
on approved bridge/empirical inputs, drift and rank-sensitivity review and
a numbered amendment with explicit steward approval. The frozen index and
16/65 failed REML coverage cells remain untouched.

Local GitHub clone is unavailable (DNS); the local isolated tests do not
establish the full locked harness, independent Conductor review or receiving
CI. The previous WP01 head passed all eight required contexts and clean-clone
comparison; shared T17 native replay remains failed. The new WP02 head needs
fresh checks. Preserve T17 ownership and all scientific acceptance criteria.
T09 remains E2 / P2 partial / P3 planned; WP02 advisory implementation is
test-verified locally, not scientifically qualified or received on main.
