---
title: PelicanBench Explorer
emoji: 🦤
colorFrom: blue
colorTo: yellow
sdk: static
app_file: index.html
pinned: false
license: apache-2.0
---

# PelicanBench Explorer

Read-only inspection of locally selected scorecard JSON and runner `results.jsonl`
files. Filter by task, model and recorded outcome, including failed/unscored trials.
Files stay in the browser: there is no upload, backend, remote data fetch or study
collection. Imported evidence labels are displayed as reported, not verified.

This replaces the Gradio server's hosted SVG evaluation with static artifact
inspection. Canonical SVG scoring remains available through the unchanged Python
`pelicanbench.explorer.evaluate` API. It does not run in this browser or have a
JavaScript substitute. For example, in an installed PelicanBench environment:

```python
from pathlib import Path
from pelicanbench.explorer import evaluate

summary, scorecard = evaluate(Path("submission.svg").read_text(encoding="utf-8"))
Path("scorecard.json").write_text(scorecard + "\n", encoding="utf-8")
print(summary)
```

Choose that `scorecard.json` in the viewer. The structural callback has no semantic
judge and cannot establish human-calibrated success. The viewer also accepts arrays
of scorecards and runner records. Each import is bounded to 2 MB and 1,000 records;
an invalid import preserves the previously accepted view.

For local viewing, run `python -m http.server --bind 127.0.0.1 --directory hf/space 8000`
from the repository and open `http://127.0.0.1:8000`. Hosting uses the official
[Hugging Face static Space SDK](https://huggingface.co/docs/hub/spaces-sdks-static).
No Python or npm dependencies are installed by this Space.
