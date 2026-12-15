#!/usr/bin/env bash
set -euo pipefail

PB_CLONE_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if [[ "$(uname -s)" == "Darwin" ]]; then
  PB_CLONE_DYLD_PATHS="/opt/homebrew/opt/cairo/lib:/opt/homebrew/lib:/usr/local/opt/cairo/lib:/usr/local/lib:/usr/lib"
  if [[ -n "${PB_CAIRO_LIBRARY_DIR:-}" ]]; then
    if [[ "$PB_CAIRO_LIBRARY_DIR" != /* || ! -f "$PB_CAIRO_LIBRARY_DIR/libcairo.2.dylib" ]]; then
      printf '%s\n' 'PB_CAIRO_LIBRARY_DIR must name an absolute Cairo library directory.' >&2
      exit 1
    fi
    PB_CLONE_DYLD_PATHS="$PB_CAIRO_LIBRARY_DIR:$PB_CLONE_DYLD_PATHS"
  fi
  # Reconstruct this in the child harness too: macOS system shells can strip DYLD_*.
  export DYLD_FALLBACK_LIBRARY_PATH="$PB_CLONE_DYLD_PATHS${DYLD_FALLBACK_LIBRARY_PATH:+:$DYLD_FALLBACK_LIBRARY_PATH}"
fi
REF="${1:-HEAD}"
PB_CLONE_COMMIT="$(git -C "$PB_CLONE_ROOT" rev-parse --verify --end-of-options "${REF}^{commit}")"
OUTPUT="${2:-$PB_CLONE_ROOT/artifacts/clean-clone-receipt.json}"
PB_CLONE_LOG="$OUTPUT.log"
PB_CLONE_REPLAY="$OUTPUT.replay"
SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1785628800}"
if [[ -e "$OUTPUT" || -e "$PB_CLONE_LOG" || -e "$PB_CLONE_REPLAY" ]]; then
  printf '%s\n' 'Choose a new receipt path; existing verification evidence is never overwritten.' >&2
  exit 1
fi
TMPDIR_ROOT="$(mktemp -d -t pelicanbench-clean-clone-XXXXXX)"
trap 'rm -rf "$TMPDIR_ROOT"' EXIT

mkdir -p "$(dirname "$OUTPUT")"
git clone --local --no-hardlinks --quiet "$PB_CLONE_ROOT" "$TMPDIR_ROOT/repo"
git -C "$TMPDIR_ROOT/repo" checkout --detach --quiet "$PB_CLONE_COMMIT"
# Local clones do not initialize submodules automatically.  The repository contract
# requires the Conductor plugin, so materialize the pinned submodule before validation.
git -C "$TMPDIR_ROOT/repo" submodule update --init --checkout --quiet
COMMIT="$(git -C "$TMPDIR_ROOT/repo" rev-parse HEAD)"
TREE="$(git -C "$TMPDIR_ROOT/repo" rev-parse 'HEAD^{tree}')"
BEFORE="$(git -C "$TMPDIR_ROOT/repo" status --porcelain=v1 --untracked-files=all)"
if [[ -n "$BEFORE" ]]; then
  printf '%s\n' 'Clean clone was unexpectedly dirty before verification.' >&2
  exit 1
fi

(
  cd "$TMPDIR_ROOT/repo"
  export SOURCE_DATE_EPOCH
  export UV_PROJECT_ENVIRONMENT="$TMPDIR_ROOT/environment"
  uv sync --locked --extra dev --python "${PB_CLONE_PYTHON:-3.14}"
  export PATH="$UV_PROJECT_ENVIRONMENT/bin:$PATH"
  export PYTHONNOUSERSITE=1
  unset VIRTUAL_ENV PYTHONPATH
  bash scripts/harness.sh
) 2>&1 | tee "$PB_CLONE_LOG"

AFTER="$(git -C "$TMPDIR_ROOT/repo" status --porcelain=v1 --untracked-files=all)"
if [[ -n "$AFTER" ]]; then
  printf '%s\n' 'Verification changed tracked or unignored files in the clean clone.' >&2
  printf '%s\n' "$AFTER" >&2
  exit 1
fi

PB_CLONE_ROOT="$PB_CLONE_ROOT" OUTPUT="$OUTPUT" COMMIT="$COMMIT" TREE="$TREE" \
CLONE_DIRECTORY="$TMPDIR_ROOT/repo" HARNESS_LOG="$PB_CLONE_LOG" REPLAY_DIRECTORY="$PB_CLONE_REPLAY" \
SOURCE_DATE_EPOCH="$SOURCE_DATE_EPOCH" PYTHONPATH="$TMPDIR_ROOT/repo/src" \
"$TMPDIR_ROOT/environment/bin/python" - <<'PYRECEIPT'
from __future__ import annotations

import importlib.metadata
import os
import platform
import shutil
from datetime import UTC, datetime
from pathlib import Path

import cairocffi

from pelicanbench.io import content_hash, file_hash, read_json, write_json

root = Path(os.environ['PB_CLONE_ROOT'])
clone = Path(os.environ['CLONE_DIRECTORY'])
output = Path(os.environ['OUTPUT'])
log = Path(os.environ['HARNESS_LOG'])
retained_replay = Path(os.environ['REPLAY_DIRECTORY'])
source_date_epoch = int(os.environ['SOURCE_DATE_EPOCH'])
observed_cairo = cairocffi.cairo_version_string()
expected_cairo = os.environ.get('PB_EXPECTED_CAIRO_VERSION')
if expected_cairo and observed_cairo != expected_cairo:
    raise SystemExit(f'Cairo receipt runtime mismatch: expected {expected_cairo}, got {observed_cairo}')
if log.read_text(encoding='utf-8').rstrip().splitlines()[-1:] != ['HARNESS_OK']:
    raise SystemExit('Harness completion marker missing; no acceptance receipt written.')
retained_log = log
environment = {
    'python': platform.python_version(),
    'implementation': platform.python_implementation(),
    'platform': platform.platform(),
    'native': {'cairo': observed_cairo},
    'packages': sorted(
        ({'name': item.metadata['Name'], 'version': item.version}
         for item in importlib.metadata.distributions()),
        key=lambda item: item['name'].lower(),
    ),
}
if os.environ.get('PB_CAIRO_LIBRARY_DIR'):
    environment['native']['configured_cairo_binary_sha256'] = file_hash(
        Path(os.environ['PB_CAIRO_LIBRARY_DIR']) / 'libcairo.2.dylib'
    )
# Keep the bytes after the temporary clone is removed. Preserve any unexpected
# symlinks so comparison rejects them instead of silently copying external data.
shutil.copytree(clone / 'artifacts/harness-a', retained_replay, symlinks=True)
replay_manifest = retained_replay / 'run-manifest.json'
replay = read_json(replay_manifest)
receipt = {
    'schema_version': '1.1.0',
    'verification': 'local-clean-clone',
    'verified_at': datetime.now(UTC).isoformat().replace('+00:00', 'Z'),
    'source_date_epoch': source_date_epoch,
    'source_repository': root.as_posix(),
    'commit': os.environ['COMMIT'],
    'tree': os.environ['TREE'],
    'harness_result': 'HARNESS_OK',
    'harness_log': retained_log.name,
    'harness_log_sha256': file_hash(retained_log),
    'dependency_install': 'uv-sync-locked-dev',
    'pyproject_sha256': file_hash(clone / 'pyproject.toml'),
    'lock_sha256': file_hash(clone / 'uv.lock'),
    'environment': environment,
    'environment_digest': content_hash(environment),
    'replay_directory': retained_replay.name,
    'replay_manifest_sha256': file_hash(replay_manifest),
    'replay_result_hash': replay['result_hash'],
    'replay_artifacts': replay['artifacts'],
    'python': platform.python_version(),
    'platform': platform.platform(),
    'evidence_level': 'E2',
    'empirical_claim': False,
    'independent_reproduction': False,
    'limitations': [
        'Fresh locked Python environment; native runtime identity is observed, not an immutable image.',
        'Automation is technical E2 evidence and does not establish an independent study reproduction.',
    ],
}
write_json(output, receipt)
print(output)
PYRECEIPT
