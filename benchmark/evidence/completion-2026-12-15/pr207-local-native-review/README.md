# Local integration review of PR #207

These are the observed local review summary, source/runtime bindings, console logs
and pilot receipts from 15 December 2026. The exact receipt-file hashes are listed
in `review-summary.json`. It records five fresh static bundles, twelve fresh
cycling bundles, four native Blender reopens and 106 equal replay file comparisons.

The source was the dirty integration of PR #207 with main; it is explicitly not a
final-commit qualification. Relevant source hashes did not change during the native
runs. The local system Blender and isolated Chromium fallback differ from the
official pinned Blender archive and managed browser used by hosted CI. The summary
states those limits and leaves application qualification and empirical claims false.

This directory retains the observation records, not a second copy of every native
project, render and video. The pre-existing committed reference archives were also
extracted and reverified, and remain under `benchmark/evidence/advisory/t21/`.
Final-head GitHub Actions artifacts provide the receiving native execution evidence.
