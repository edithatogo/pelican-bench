#!/usr/bin/env bash
set -euo pipefail
# This script verifies the packaged run. It does not invoke a paid provider.
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
python - <<'PY'
import hashlib, json, pathlib
root = pathlib.Path('.')
manifest = json.loads((root / 'run-manifest.json').read_text())
for artifact in manifest['artifacts']:
    path = root / artifact['path']
    digest = 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != artifact['sha256']:
        raise SystemExit(f"hash mismatch: {path}")
print('verified ' + manifest['run_id'])
PY
