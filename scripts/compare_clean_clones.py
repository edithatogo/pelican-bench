#!/usr/bin/env python3
"""Compare validated E2 clean-clone receipts and retain the result."""

from __future__ import annotations

import argparse
from pathlib import Path

from pelicanbench.io import write_json
from pelicanbench.release_packaging import compare_clean_clone_receipts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipts", type=Path, nargs="+")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    write_json(args.output, compare_clean_clone_receipts(args.root, args.receipts))
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
