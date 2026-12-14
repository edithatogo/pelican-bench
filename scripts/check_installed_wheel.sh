#!/usr/bin/env bash
# Exercise the built distribution without an editable install or repository cwd.
set -euo pipefail

if [[ "$#" -ne 1 ]]; then
  printf '%s\n' 'Usage: bash scripts/check_installed_wheel.sh path/to/package.whl' >&2
  exit 2
fi
PB_WHEEL_PATH="$(python -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).resolve())' "$1")"
PB_WHEEL_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PB_WHEEL_TMP="$(mktemp -d -t pelicanbench-wheel-XXXXXX)"
trap 'rm -rf "$PB_WHEEL_TMP"' EXIT

cd "$PB_WHEEL_ROOT"
uv export --locked --no-dev --no-emit-project --format requirements.txt \
  --output-file "$PB_WHEEL_TMP/runtime.txt" --quiet
uv venv --python "$(command -v python)" "$PB_WHEEL_TMP/env"
uv pip install --python "$PB_WHEEL_TMP/env/bin/python" --require-hashes \
  --requirements "$PB_WHEEL_TMP/runtime.txt"
uv pip install --python "$PB_WHEEL_TMP/env/bin/python" --no-deps "$PB_WHEEL_PATH"

(
  cd "$PB_WHEEL_TMP"
  unset PYTHONPATH
  export PYTHONNOUSERSITE=1
  "$PB_WHEEL_TMP/env/bin/python" -I - <<'PY'
import sys
from pathlib import Path

import pelicanbench

assert Path(pelicanbench.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
PY
  "$PB_WHEEL_TMP/env/bin/pelicanbench" --help >/dev/null
  "$PB_WHEEL_TMP/env/bin/pelicanbench" run-fixture --output run >/dev/null
  "$PB_WHEEL_TMP/env/bin/python" -I - <<'PY'
import json
from pathlib import Path

manifest = json.loads(Path("run/run-manifest.json").read_text())
assert manifest["model_id"] == "pelicanbench/fixture"
assert len(manifest["task_ids"]) == 1
media_types = {item["media_type"] for item in manifest["artifacts"]}
assert {"image/svg+xml", "image/png"} <= media_types
print("INSTALLED_WHEEL_OK")
PY
)
