# Provider credential redaction: survivor rechecks

The [bounded plan](../benchmark/mutation/provider-redaction-survivors-v1.json)
rechecks all eleven `_redact_provider_secret` survivors from the retained
`ef77d632` native mutation campaign. It adds twelve behavior assertions for
complete credential removal, preservation of neighboring data and unchanged
provider input. The production redactor, native target inventory and historical
results are unchanged.

The [execution receipt](evidence/provider-redaction-mutation-2026-12-16.json)
binds this work to the actual generated native functions, canonical source,
selected tests, runner, witness plugin and retained raw evidence. The original
[full native result](../benchmark/evidence/t00-t20-finalization-2026-12-15/native-ef77d632/native-receipt.json)
remains **5,122 tested, 3,677 killed and 1,445 survived**. This supplementary
source replay does not calculate an updated full native score.

## Why the existing assertions were insufficient

The existing integration tests checked that neither the complete credential nor
its complete JSON-escaped representation appeared in retained output. Those
assertions allowed two partial-redaction mutants to survive: their matching
pattern omitted the first or last escaped character. The result no longer
contained the whole credential, but it retained a credential edge character.
The shortened pattern could also replace unrelated partial lookalikes.

The new tests spell the literal and JSON-escaped forms of synthetic quoted,
backslash-containing and Unicode credentials independently. They require the
complete match to become exactly `[REDACTED]`, preserve surrounding text and
nested metadata, and leave the provider's input object unchanged. No real
credential, provider request, participant record or sealed task is used.

These are injected faults in a tested, unchanged implementation. This work does
not report an observed credential leak from the current production source.

## All selected survivors remain accounted for

| Native mutant suffix | Effect of the injected fault | Existing integration tests | Added assertions |
| --- | --- | --- | --- |
| 13 | Match starts one character too late | Survived | Killed: nine test calls fail |
| 15 | Match ends one character too early | Survived | Killed: nine test calls fail |
| 16 | Replacement marker becomes `XX[REDACTED]XX` | Survived | Killed: six test calls fail |
| 22, 26, 27, 28 | Change only the list `typing.cast` annotation | Survived | Survived; retained as runtime-equivalent |
| 37, 41, 42, 43 | Change only the dictionary `typing.cast` annotation | Survived | Survived; retained as runtime-equivalent |

The full identifiers begin with
`pelicanbench.adapters.x__redact_provider_secret__mutmut_`. Mutant 16 violates
the diagnostic marker contract; it is not counted as an additional disclosure
fault. The eight annotation mutants remain survivors in both native history and
this replay. Python's [`typing.cast` contract](https://docs.python.org/3.14/library/typing.html#typing.cast)
returns its value unchanged at runtime. That narrow equivalence does not assert
equivalent static type checking or reclassify other survivors.

## Execution and provenance

The native artifact was downloaded by its GitHub artifact identity and its full
41,602,233-byte archive matched the retained SHA-256. Each selected generated
function's AST equals the corresponding one-site source replacement after
normalizing only the function name. The original generated function also equals
the unchanged canonical function. The comparison records its Python AST schema.

On locked CPython 3.14.11, a fresh unchanged baseline and all eleven source
replays passed the existing three credential-retention integration cases. With
the new twelve-case test file, the existing witnessed runner completed all eleven
replays in 9.14 seconds: **three killed and eight survived**, with every expected
outcome met. All twelve selected tests reached their call phase and executed the
target body in every trial. Module paths and source hashes matched; no baseline,
collection, setup, timeout or infrastructure failure supplied a kill.

The focused redaction and retained-response suite passed **42 tests**. Ruff and
its formatter passed. An earlier passing replay before a quote-formatting change
is retained separately; the final receipt names the formatted test snapshot.
Each replay's 97 package/test inputs was retained and verified against its
recorded hashes. The complete repository harness and current hosted receiving
remain separate integration requirements.

## Reproduce the bounded campaign

Use the repository's locked development environment:

```bash
python scripts/run_source_mutation_campaign.py \
  --plan benchmark/mutation/provider-redaction-survivors-v1.json \
  --output artifacts/provider-redaction-mutation \
  --workspace-parent /tmp/pelicanbench-provider-redaction
```

The output directory must be new. The existing runner preserves the baseline,
logs, actual mutated source, import hashes and test-call witnesses; it fails if
an expected kill survives or any expected survivor changes disposition. The
[mutation workflow](../.github/workflows/mutation.yml) runs this plan alongside
the existing decorated-method campaign and retains its separate output. The
complete native campaign still includes every configured target and selected
test directory. This eleven-case triage does not close broader survivor review,
independent adversarial studies or T17's P2/P3 requirements.
