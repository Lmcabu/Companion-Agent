#!/usr/bin/env python3
"""Create deterministic token-aware chunks from extracted Markdown."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from companion_guide.chunk import (  # noqa: E402
    DEFAULT_EMBEDDING_MODEL,
    DEFAULT_MAX_TOKENS,
    DEFAULT_OVERLAP_TOKENS,
    TiktokenTokenizer,
    chunk_source,
    write_chunking_report,
)
from companion_guide.models import ManifestError, load_manifest  # noqa: E402
from companion_guide.paths import DEFAULT_MANIFEST, CorpusPaths  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Chunk extracted Companion Guide Markdown for embedding."
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--data-root", type=Path, default=None)
    parser.add_argument("--source-id", default=None)
    parser.add_argument("--topic", default=None)
    parser.add_argument("--max-sources", type=int, default=None)
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    parser.add_argument("--overlap-tokens", type=int, default=DEFAULT_OVERLAP_TOKENS)
    parser.add_argument("--model", default=DEFAULT_EMBEDDING_MODEL)
    parser.add_argument("--force", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    paths = CorpusPaths(args.data_root)
    paths.ensure()
    try:
        manifest = load_manifest(args.manifest)
        sources = manifest.filter(
            source_id=args.source_id,
            topic=args.topic,
            enabled_only=True,
            max_sources=args.max_sources,
        )
    except ManifestError as exc:
        logging.error("%s", exc)
        return 2

    tokenizer = TiktokenTokenizer(args.model)
    counts: dict[str, int] = {}
    errors: dict[str, str] = {}
    for source in sources:
        if not paths.markdown_path_for(source.id).is_file():
            if args.source_id:
                errors[source.id] = "Missing extracted Markdown"
            continue
        try:
            chunks = chunk_source(
                source,
                paths,
                tokenizer=tokenizer,
                max_tokens=args.max_tokens,
                overlap_tokens=args.overlap_tokens,
                force=args.force,
            )
            counts[source.id] = len(chunks)
            logging.info("%s: %d chunks", source.id, len(chunks))
        except Exception as exc:  # noqa: BLE001 - continue other sources
            errors[source.id] = f"{type(exc).__name__}: {exc}"
            logging.error("%s: %s", source.id, exc)

    report = write_chunking_report(
        source_counts=counts,
        errors=errors,
        paths=paths,
        max_tokens=args.max_tokens,
        overlap_tokens=args.overlap_tokens,
    )
    print(
        f"Chunking complete: {sum(counts.values())} chunks from "
        f"{len(counts)} sources ({len(errors)} errors); report: {report}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
