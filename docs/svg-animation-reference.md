# Supplementary SVG animation reference

This is the separately named `svg-video` reference-fixture path for the four
cycling-context briefs. It adds a technical capture slice of T15-P1-W01. It does
not change the 24 primary cells, the existing video-3D profile, static SVG
acceptance, or the frozen r10 study protocol.

## Source, timing and output

`scripts/build_cycling_svg_animation.py` reuses the original authored context
builder and public pelican/bicycle fixture. It freezes an SVG derivative and its
unchanged static parent for each setting before capture starts. These four
derivatives share authored fixture lineage; they are not four independently
created model samples. No model is called.

The separate `cycling-context-svg-video/0.1` profile fixes:

| Property | Value |
| --- | --- |
| Duration | 4 seconds |
| Sampling | 12 fps; exactly 48 frames |
| Frame times | `i / 12`, for `i = 0..47`; the 4-second endpoint is excluded |
| Frame size | 512 × 512 pixels, device scale factor 1 |
| Authored coordinate system | SVG `viewBox="0 0 800 800"` |
| Camera and setting | Fixed, one shot |
| Audio | None |

The capture helper loads the frozen SVG document once, pauses its native SMIL
timeline, and sets the exact time for each frame. The W3C
[SVGSVGElement interface](https://www.w3.org/TR/SVG11/struct.html#InterfaceSVGSVGElement)
defines the native pause, current-time and animation-state operations used here.
The source is not regenerated or executed as authoring code for each frame.

`web/scene-renderer/svg-animation-cli.mjs` verifies the frozen source, parent,
profile, capture-helper and browser-lock hashes before capture. It rejects
unexpected SVG elements, active/external attributes, declarations/entities and
out-of-profile animation settings. Browser requests are blocked and any attempted
request fails qualification. Source size, element count, frame size, video size
and runtime are bounded. The process uses a sandbox-disabled browser only for
these trusted authored fixtures; this helper is not an intake path for arbitrary
untrusted submissions.

The receipt binds the source and profile to the ordered frame hashes, observed
native timeline/transform states, video bytes, actual ffprobe output and runtime
identity. `ordered_frame_sha256` hashes the UTF-8 concatenation of the 48 prefixed
frame hashes in order, separated by newlines and ending with a newline.
`profile_sha256` and `runtime_sha256` use compact JSON with sorted keys. FFmpeg
encodes the retained PNG sequence with the repository's fixed H.264 options;
ffprobe must observe one 512 × 512 video stream, 48 decoded frames, 12 fps and a
4-second duration. The same frozen beach asset is captured again in a fresh
browser and directory; both frame and video hashes must match.

## Running the bounded reference

Use the repository's locked scene-renderer dependencies and a locally available
Chromium, FFmpeg and ffprobe. The browser dependency lock is unchanged. The local
qualification used the existing extracted Chromium runtime; it did not install a
new runtime or call an external service.

```sh
PYTHONPATH=src python scripts/build_cycling_svg_animation.py \
  --output /absolute/fresh/svg-animation-attempt
```

For an existing explicit browser runtime, set `PELICAN_CHROMIUM_EXECUTABLE` to its
absolute executable path and `PELICAN_CHROMIUM_SOURCE` to its provenance. The
receipt records the observed browser version and executable hash. Optional
`PELICAN_FFMPEG_EXECUTABLE` and `PELICAN_FFPROBE_EXECUTABLE` select existing media
tools; their observed versions and hashes are also retained. `--freeze-only`
writes all four frozen declarations without claiming that capture succeeded.
Existing output directories are rejected. A failed attempt stays available and
the next attempt must use a fresh directory.

Focused contract verification is available without a live browser:

```sh
python -m pytest -q tests/test_cycling_svg_animation.py
node --test web/scene-renderer/svg-animation-test.mjs
```

## Evidence and remaining gates

The checked-in readable receipt and compact recovery archive are under
`benchmark/evidence/advisory/t15/svg-animation/`. The receipt records the actual
four-setting capture and complete same-runtime beach replay. It also identifies
the earlier failed attempts and retains their partial outputs in the archive.
Recover the original recorded PNGs, SVGs, videos, declarations, logs and capture
reports by extracting the archive; verify its SHA-256 against the readable
receipt first. The archive also retains the helper versions needed to interpret
the earlier attempt. Runtime executable binaries are identified by hash but are
not redistributed inside the archive.

The visual witness is deliberately limited: a rigid pelican and bicycle translate
through a short scene segment while visible spokes rotate. Limbs and cranks do
not pedal; wheel rotation is illustrative. In particular, the velodrome fixture
does not establish the brief's required fixed-gear crank coupling. There is no
validated terrain contact, suspension, plausible biomechanics, temporal/semantic
calibration or physics score. Pixel changes and changed native transforms prove
motion capture, not successful riding. The second capture is a same-runtime
determinism check, not independent reproduction.

Native `penpot-app-video` remains unqualified. This reference neither supplies
Penpot animation support nor promotes any model condition or scientific result.
T15 still requires its separate native application gates, useful temporal
calibration and an independently evidenced application/model study before any
broader completion or performance claim.

## Binary privacy scope

The retained TAR/XZ includes 553 PNG and 11 MP4 paths across all attempts.
The changed text-ZIP privacy lane does not inspect those media contents.
Source and artifact integrity checks do not imply visual privacy clearance.
