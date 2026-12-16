#!/usr/bin/env bash
set -euo pipefail

REMOTE_URL="${PELICANBENCH_REMOTE_URL:-https://github.com/edithatogo/pelican-bench.git}"
BRANCH="${PELICANBENCH_BRANCH:-main}"
APPLY_REMOTE="${PELICANBENCH_APPLY_REMOTE:-0}"
SYNC_ISSUES="${PELICANBENCH_SYNC_ISSUES:-0}"
PUBLISH_HF="${PELICANBENCH_PUBLISH_HF:-0}"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

echo "PelicanBench bootstrap: $ROOT"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 with venv and pip support is required." >&2
  exit 1
fi

# Keep the resolver outside the project environment: uv may replace that
# environment when selecting Python 3.14. Never fall back to unlocked pip.
PB_BOOTSTRAP_DIR="$(mktemp -d -t pelicanbench-bootstrap-XXXXXX)"
trap 'rm -rf "$PB_BOOTSTRAP_DIR"' EXIT
python3 -m venv "$PB_BOOTSTRAP_DIR"
"$PB_BOOTSTRAP_DIR/bin/python" -m pip install \
  --index-url https://pypi.org/simple --require-hashes --only-binary=:all: \
  --no-deps --force-reinstall --requirement tooling/uv-bootstrap-requirements.txt
export PATH="$PB_BOOTSTRAP_DIR/bin:$PATH"
UV_PROJECT_ENVIRONMENT="$ROOT/.venv" uv sync --locked --all-extras --dev --python 3.14
# uv does not activate the environment it creates. The harness uses ``python``.
# shellcheck disable=SC1091
source .venv/bin/activate

if [[ -x scripts/harness.sh ]]; then
  scripts/harness.sh
else
  python -m pytest
fi

if [[ "$APPLY_REMOTE" == "1" ]]; then
  PB_CURRENT_BRANCH="$(git symbolic-ref --quiet --short HEAD)" || {
    echo "Refusing remote application from a detached HEAD." >&2
    exit 1
  }
  if [[ "$PB_CURRENT_BRANCH" != "$BRANCH" ]]; then
    echo "Refusing to rename the current branch; select the intended branch explicitly." >&2
    exit 1
  fi
  if PB_CURRENT_REMOTE="$(git remote get-url origin 2>/dev/null)"; then
    if [[ "$PB_CURRENT_REMOTE" != "$REMOTE_URL" ]]; then
      echo "Refusing to replace the existing origin; review the remote explicitly." >&2
      exit 1
    fi
  else
    git remote add origin "$REMOTE_URL"
  fi
  git push --set-upstream origin "$BRANCH"
  git push origin --tags
fi

if [[ "$SYNC_ISSUES" == "1" ]]; then
  python scripts/sync_github_issues.py --apply
  python scripts/create_github_project.py --apply || true
fi

if [[ "$PUBLISH_HF" == "1" ]]; then
  python scripts/setup_huggingface.py --apply
fi

echo "Bootstrap complete."
