# Cycling-context reference evidence

This is **E2 engineering evidence** for `pelican-cycling-context/0.1`, recorded
15 December 2026 in Australia/Brisbane. The reference programs are hand-authored.
They are not model attempts, a semantic gold standard, calibrated physics,
live Penpot/Blender MCP qualification, or an executed 24-cell comparison.

## What passed

- Four static SVG bundles, each with a safe source and a 512-square preview.
- Four Three.js and four Blender-Python video bundles, each retaining its static
  GLB, four views, frozen animation, 48 PNG frames and four-second MP4 at 12 fps.
- Native reopen of all four Blender projects, preserving object counts and exact
  static/animated re-export bytes on the recorded runtime.
- Two same-runtime beach replays, one per 3D producer: all four views, 48 video
  frames and the MP4 matched byte-for-byte. This is not a cross-machine guarantee.
- Full repository harness: 971 tests passed, one optional genuine SHACL test
  skipped locally, 91.18% branch-aware coverage and 93.6% public type completeness.
- All eight Node tests passed. All five earlier archived scene receipts reproduce
  exactly after the shared inventory helper extraction.

See [verification.json](verification.json) for source hashes, observed checks,
artifact hashes and unavailable local lanes. The required CI lanes remain
enabled, including Rust, ontology/SHACL and the dependency audit. The PR checks
record hosted results separately; this local report does not predict them.

## Review the outputs

![Four cycling settings across SVG, Three.js, Blender and video snapshots](contact-sheet.png)

| Setting | Three.js video preview |
|---|---|
| Beach footpath | [beach-footpath.mp4](beach-footpath.mp4) |
| Velodrome | [velodrome.mp4](velodrome.mp4) |
| Mountain-bike enduro | [enduro-world-championships.mp4](enduro-world-championships.mp4) |
| Belgian classic | [belgian-cobbled-classic.mp4](belgian-cobbled-classic.mp4) |

The contact sheet and clips make the fixtures reviewable. They do not substitute
for a source-independent assessment. Simple reference geometry and two-segment
leg animation leave anatomy, contact, suspension, race realism and other semantic
limitations available for future judgement rather than automatically passing them.

## Complete evidence and replay

Two independently extractable archives contain all 694 retained files: native
sources/projects, static/animated GLBs, original and replay frames/videos,
validator/media reports, declarations, logs and receipts. Keeping the producers
in separate archives keeps each download small. Both extract into one shared
evidence directory without overlapping files.

| Archive | Files | SHA-256 |
|---|---:|---|
| [SVG and Three.js](cycling-threejs-svg-reference-20261215.tar.xz) | 354 | `22b5bd1e37ce61f7faf6ca67b3c4f9cf3efad433c828718706dc5ebf5d7fd570` |
| [Blender](cycling-blender-reference-20261215.tar.xz) | 340 | `04d283899674c0f54262a0ef1b515969c82169e9365775d7767ca5ee62d8e610` |

All 12 sealed bundle receipts were reproduced exactly after archive extraction.

```bash
mkdir -p artifacts/cycling-evidence-extracted
tar -xJf benchmark/evidence/advisory/t21/cycling-context/cycling-threejs-svg-reference-20261215.tar.xz \
  -C artifacts/cycling-evidence-extracted
tar -xJf benchmark/evidence/advisory/t21/cycling-context/cycling-blender-reference-20261215.tar.xz \
  -C artifacts/cycling-evidence-extracted
uv run --frozen python -m pelicanbench.cycling_cli verify \
  --bundle artifacts/cycling-evidence-extracted/threejs/beach-footpath
```

For a new run, follow the [programme](../../../../../docs/cycling-context-programme.md)
and [renderer instructions](../../../../../web/scene-renderer/README.md):

```bash
uv run --frozen python scripts/run_cycling_reference_pilot.py --output artifacts/cycling-replay
```

Use a fresh output directory. The local run used Blender 4.3.2, Python 3.14.11,
Three.js 0.187.0, Playwright 1.66.0, FFmpeg 7.1.6 and an explicitly recorded
`@sparticuz/chromium@158.0.1` runtime override after the Playwright download was
unavailable. Actual versions, binaries, source hashes and graphics backend are
retained in each bundle. CI downloads and checksum-verifies the official Blender
4.3.2 reference archive and uses Playwright's managed Chromium. These are distinct
capture environments, with no assumed pixel equivalence.

The 12 bundles comprise four SVG creations and eight 3D video creations with
linked static derivatives. The [pilot receipt](pilot-receipt.json) records zero
model attempts. Penpot helpers are implemented but await a live session; Blender
Python references remain distinct from official MCP control. Supplementary SVG
and Penpot animation, model execution, calibrated comparison and independent
reproduction remain open under T15/T21.
