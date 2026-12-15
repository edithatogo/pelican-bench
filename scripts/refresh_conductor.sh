#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# The index gitlink is the candidate dependency. The lock and review bind its
# accepted source and local adaptations; a bot update cannot silently rewrite them.
git -C "$ROOT" submodule update --init --checkout -- .agents/plugins/conductor
python "$ROOT/scripts/sync_conductor_install.py" "$@"
