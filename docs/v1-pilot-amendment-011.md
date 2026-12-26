# V1 pilot amendment 011: protocol and toolchain re-freeze

- Date: 2026-12-26
- Owner approval: Dylan approved the protocol/toolchain re-freeze on 2026-12-26.
- Protocol revision: `PB-PROTOCOL-2026.08-r11` (supersedes `PB-PROTOCOL-2026.08-r11`; r10 lock archived at `benchmark/protocol/archive/v1-study-lock-r10.json`).
- Reason: merged adapter/runner changes and toolchain inputs (render.py, pyproject.toml, uv.lock) drifted from the r10 frozen hashes reported by `scripts/validate_t14_prefreeze_preparation.py`.
- Effect: the study protocol lock and renderer toolchain qualification are regenerated from current main inputs. No empirical, human-rating, publication, or independent-reproduction promotion is claimed.
