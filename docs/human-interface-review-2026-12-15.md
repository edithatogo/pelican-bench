# Human-interface and application-reference review — 15 December 2026

This review covers technical improvements in T07, T15 and T18. T14 was inspected
without changing its frozen artifacts, ratings, protocol or authority decisions.
The evidence is E2 technical and synthetic evidence; no participant was recruited
and no model attempt or human rating was generated.

## T18: a working accessibility practice interface

The historical `hf/human-calibration/app.py` references an absent `example.svg`,
accepts repeated first-stage submissions, and exposes independent criterion and
pairwise callbacks. Its bytes are bound in the accepted governance packet, so
they remain unchanged. `hf/human-calibration/reference_v2.py` is a separately
versioned local practice interface using two existing first-party public fixtures.

The v2 controller reuses `CalibrationSession`: the server validates stage order,
locks each valid response once, and rejects invalid inputs without changing earlier
responses. Hiding a widget is not the enforcement mechanism. The public prompt is
returned only after a valid first-stage response. The images are rasterized; SVG
element labels do not enter the practice image's accessible name.

The interface has labelled controls, keyboard numeric entry, visible focus,
live status/error regions, distinct A/B/tie buttons, text wrapping, responsive
layout, enlargement and reduced-motion styles. Rating fields start empty. Stop
replaces the server controller and clears all visible inputs. Text-supported
practice offers an authored image description before the first stage, and states
explicitly that this mode cannot measure blind recognition.

The [browser receipt](../benchmark/evidence/track-completion-2026-12-15/t18-reference-browser-check.json)
records actual Chromium execution of the complete keyboard workflow, validation
errors, stage disclosure, reset, session isolation, a 320-pixel viewport, 200% CSS
zoom, reduced motion, and browser network/storage observations. These are automated
technical checks. They are not a screen-reader evaluation, native-browser-zoom
qualification, WCAG conformance claim, participant co-design or usability study.

### Local operation and lifecycle

Use the separate [locked practice runtime](../hf/human-calibration/reference-v2-runtime/README.md)
from the repository root, with Python 3.14 and `uv==0.11.8`:

```bash
export UV_PROJECT_ENVIRONMENT="$PWD/artifacts/human-reference-venv"
uv sync --locked --project hf/human-calibration/reference-v2-runtime --python 3.14
GRADIO_ANALYTICS_ENABLED=False "$UV_PROJECT_ENVIRONMENT/bin/python" \
  hf/human-calibration/reference_v2.py --port 7860
```

The launcher binds to `127.0.0.1`, disables sharing, analytics, monitoring and run
history, blocks direct repository file serving, caps session state at eight
sessions, and sets a 15-minute state TTL and a five-minute cache-age rule. Inputs
are practice-only and held temporarily in process memory. Reset is not a qualified
participant-erasure mechanism. There is no recruitment, authentication, consent,
assignment service, durable response store or production deployment.

The original tested dependency snapshot is
[`t18-reference-runtime-requirements.txt`](../benchmark/evidence/track-completion-2026-12-15/t18-reference-runtime-requirements.txt).
That historical snapshot contains `orjson==3.13.0`, subsequently identified with
four advisories; the original browser receipt establishes interface behavior, not
a secure runtime. Both historical files remain unchanged. The corrected optional
leaf excludes that distribution, pins the vendor's MeteorJSON replacement and
checks exact versions, import identity, the disclosed collision regression and
the 31 May 2027 maintenance deadline before importing Gradio. Generic pip
resolution is unsupported because it can reinstall the vulnerable dependency.
The new audit and actual browser check are recorded separately in
[`t18-safe-runtime-qualification.json`](../benchmark/evidence/track-completion-2026-12-15/t18-safe-runtime-qualification.json).
This leaf remains separate from the core benchmark dependency contract. Dependency
review and operational controls must be repeated before any production adoption.
The [Gradio State](https://www.gradio.app/docs/gradio/state) and
[Blocks](https://www.gradio.app/docs/gradio/blocks) documentation describe the state,
cleanup and launch controls used here.

To repeat the browser check, supply a Python interpreter with the pinned reference
dependencies and an installed Chromium binary. The checking interpreter needs
Playwright. The checker launches the local server and browser together and stops
the server on success or failure:

```bash
python scripts/check_human_reference_browser.py \
  --app-python /absolute/path/to/reference-python \
  --browser /absolute/path/to/chromium \
  --output artifacts/human-reference-browser-check.json
```

An interface upgrade requires rerunning the controller tests and browser check;
receipts bind the precise code, style and fixture bytes. V2 does not replace the
governed v1 app or the original study protocol. If an accessibility complaint or a
disclosure/order defect appears, stop practice, preserve only a non-identifying
technical failure report and review the change before reuse. No participants or
ratings are migrated between the historical reference and this practice component.

### Remaining T18 acceptance

T18 remains active. Its work package requires recorded participant co-design and
an accessibility audit of the production study UI. Actual assistive-technology
testing, recruitment/consent execution, study runtime/store qualification, real
human-in-the-loop evaluation and independent human review remain outstanding.
The scoped calibration determination is not automatically extended to a materially
different accessibility study or collection platform.

## T07: correct agreement under randomized presentation

The agreement helper previously grouped A/B presentations as different items,
counted repeated votes from the same rater as independent, and let singleton items
alter the chance-agreement marginal without contributing observed comparisons.
The corrected helper canonicalizes artifact-pair identity, rejects duplicate
raters within the same task/pair/criterion, and excludes singleton items from both
agreement calculations. The report's `votes` field still counts all input votes.

The [before/after receipt](../benchmark/evidence/track-completion-2026-12-15/t07-agreement-regression.json)
binds synthetic examples and source hashes. Reversed presentations now compare the
same winners; one rater repeating an answer no longer produces perfect inter-rater
agreement; the singleton example's kappa changes from −1.25 to −1.0.

This is an observable diagnostic-statistic correction. Affected **unfrozen**
summaries must be recomputed with the implementation revision recorded. Existing
results and T14 frozen artifacts are preserved. It does not establish empirical
calibration or replace the planned crossed rater/judge/task analysis.

## T15: reject mismatched native checkpoints before editing

`inspectReference` now validates the checkpoint version, condition and attempt,
a unique bounded shape inventory, the actual board type/name, the frame's identity
and type, and each shape's ancestry within that board. Grouping inside the board is
permitted; moved shapes, cyclic/deep ancestry and misdirected frames fail before
export or edit. The check uses the documented
[ShapeBase.parent](https://doc.plugins.penpot.app/interfaces/ShapeBase) relationship.

Twenty-seven Node mock contracts cover the plain reference, all four cycling
contexts, grouping and malformed/stale checkpoints. They verify this helper's
boundary behavior, not a live Penpot deployment, native save/reopen or independent
replay. Those application acceptance requirements remain open.

## T14: preserved scientific gates

T14 remains at its recorded E2 procedural freeze. Eligible human calibration,
independent challenge and witnessed recovery evidence are still required for
closure. This review creates no new ratings, freeze, analysis, unblinding,
promotion, release, attestation or publication decision.
