"""Versioned corpus annotation commands, separate from the frozen benchmark CLI."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from .corpus import (
    CORPUS_PIPELINE_VERSION,
    LEGACY_CORPUS_PIPELINE_VERSION,
    annotate_document,
    corpus_summary,
)
from .io import read_jsonl, write_json, write_jsonl


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    annotate = commands.add_parser("annotate-corpus", help="Annotate permitted source documents")
    annotate.add_argument("--source", type=Path, required=True, help="Source JSONL")
    annotate.add_argument("--output", type=Path, required=True, help="Annotation JSONL destination")
    annotate.add_argument(
        "--pipeline-version",
        choices=(CORPUS_PIPELINE_VERSION, LEGACY_CORPUS_PIPELINE_VERSION),
        default=CORPUS_PIPELINE_VERSION,
        help="0.2.0 binds document identity; 0.1.0 replays historical source-only IDs",
    )
    # argparse validates the version before reading any rows, including empty input.
    args = parser.parse_args(argv)
    annotations = [
        annotate_document(item, pipeline_version=args.pipeline_version)
        for item in read_jsonl(args.source)
    ]
    write_jsonl(args.output, annotations)
    write_json(args.output.with_suffix(".summary.json"), corpus_summary(annotations))
    print(f"Annotated {len(annotations)} documents")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
