# Local practice UI runtime

This optional leaf runs `../reference_v2.py` with a locked Python 3.14 runtime.
It does not alter the original governed `../app.py`, authorize participant
collection or qualify a production study service.

## Supported installation

From the repository root, using `uv==0.13.15` and Python 3.14:

```bash
export UV_PROJECT_ENVIRONMENT="$PWD/artifacts/human-reference-venv"
uv sync --locked --project hf/human-calibration/reference-v2-runtime --python 3.14
GRADIO_ANALYTICS_ENABLED=False "$UV_PROJECT_ENVIRONMENT/bin/python" \
  hf/human-calibration/reference_v2.py --port 7860
```

The launcher is limited to loopback and practice inputs. Use normal Python
startup: the pinned compatibility package's `.pth` hook must run before imports.
Do not use generic `pip install gradio` or `pip install -r` as a substitute for
this leaf's `uv` exclusion. Those dependency resolvers can reinstall the vulnerable
`orjson` distribution; the entry guard will then refuse startup.

## JSON dependency correction

The historical T18 runtime receipt records `orjson==3.13.0`, which has four
reported advisories: PYSEC-2026-4403, PYSEC-2026-4404, PYSEC-2026-4405 and
PYSEC-2026-4406. The historical receipt remains unchanged and must not be used as
evidence of a secure runtime. This leaf excludes that distribution and pins
`meteorjson[orjson]==3.13.0` with `meteorjson-orjson==0.1.0`, following the
[vendor's replacement instructions](https://blog.trailofbits.com/2026/12/10/unpatched-critical-vulnerabilities-in-orjson/).
The replacement source commit is
`bdfa9aea7d3fc5b83f776465f6f19f447631c641`; the existing
[source record](../../openenv/runtime-sources.json) binds wheel hashes and
PyPI-reported publisher provenance. The distribution is not renamed, and no
advisory is suppressed.

The shared `pelicanbench.optional_runtime.verify_json_runtime` guard runs before
Gradio. It checks that the vulnerable distribution is absent, both replacement
versions match, `orjson` imports are the replacement module, and the disclosed
key-cache collision example retains both distinct keys. Startup also fails after
**31 May 2027**, the replacement vendor's maintenance deadline. A supported
dependency plan must be reviewed before that date. Core benchmark imports do not
activate the guard or require this optional runtime.

Gradio's unchanged package metadata still requires `orjson`. Generic metadata
checks may therefore report it missing. The replacement satisfies the actual
import/API boundary; it does not fabricate an `orjson` distribution to silence
metadata checks.

## Audit and repeat the browser check

The adjacent `../requirements-reference-v2.txt` is the hash-bound export of this
leaf's third-party runtime closure, excluding the local editable benchmark source.
Regenerate it and run the same strict audit without ignored advisories:

```bash
uv export --project hf/human-calibration/reference-v2-runtime --locked --no-dev \
  --no-emit-project --no-emit-package pelicanbench --format requirements.txt \
  --output-file hf/human-calibration/requirements-reference-v2.txt > /dev/null
uv tool run --from pip-audit==2.10.1 pip-audit --strict --disable-pip \
  --no-deps --require-hashes \
  --requirement hf/human-calibration/requirements-reference-v2.txt
```

The existing browser checker needs Playwright in its checking interpreter and an
explicit installed Chromium binary. The application interpreter is the isolated
leaf environment above:

```bash
python scripts/check_human_reference_browser.py \
  --app-python "$UV_PROJECT_ENVIRONMENT/bin/python" \
  --browser /absolute/path/to/chromium \
  --output artifacts/human-reference-safe-runtime-browser.json
```

The new receipt records the actual audited closure, runtime guard and browser
flow separately from the original T18 receipt. It establishes local E2 software
checks only. Actual co-design, native assistive-technology testing, consent,
production storage and human study evidence remain outstanding.
