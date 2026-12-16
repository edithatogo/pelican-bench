#!/usr/bin/env python3
"""Run or replay the bounded public SVG fuzz corpus under an external deadline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pelicanbench.fuzz_corpus import (  # ruff: ignore[module-import-not-at-top-of-file]
    replay_failure,
    run_corpus_campaign,
)
from pelicanbench.io import write_json  # ruff: ignore[module-import-not-at-top-of-file]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--corpus", type=Path, default=ROOT / "benchmark/fixtures/fuzz-corpus/manifest.json"
    )
    mode.add_argument("--replay", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cases", type=int, default=130)
    parser.add_argument("--seed", type=int, default=20261216)
    parser.add_argument("--max-minimization-evaluations", type=int, default=64)
    args = parser.parse_args()
    try:
        if args.replay:
            args.output.mkdir(parents=True, exist_ok=False)
            report = replay_failure(args.replay, root=ROOT)
            report_path = write_json(args.output / "replay.json", report)
            success = report["reproduced"] is True
        else:
            report = run_corpus_campaign(
                args.corpus,
                args.output,
                root=ROOT,
                cases=args.cases,
                seed=args.seed,
                max_minimization_evaluations=args.max_minimization_evaluations,
            )
            report_path = args.output / "campaign.json"
            success = report["passed"] is True
    except (ValueError, OSError) as error:
        # Exceptions may embed malformed source. Report only the exception class.
        print(json.dumps({"error_type": type(error).__name__, "success": False}), file=sys.stderr)
        return 2
    print(json.dumps({"report": str(report_path), "success": success}))
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
