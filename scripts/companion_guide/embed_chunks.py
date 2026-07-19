#!/usr/bin/env python3
"""Embed chunk artifacts and optionally sync them to Supabase pgvector."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from companion_guide.chunk import DEFAULT_EMBEDDING_MODEL  # noqa: E402
from companion_guide.embeddings import (  # noqa: E402
    DEFAULT_BATCH_SIZE,
    DEFAULT_EMBEDDING_DIMENSIONS,
    OpenAIEmbeddingProvider,
    embed_chunk_file,
    read_embeddings,
    write_embedding_report,
)
from companion_guide.models import ManifestError, load_manifest  # noqa: E402
from companion_guide.paths import DEFAULT_MANIFEST, CorpusPaths  # noqa: E402
from companion_guide.retrieval import SupabaseVectorStore  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate OpenAI embeddings and optionally upload to Supabase."
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--data-root", type=Path, default=None)
    parser.add_argument("--source-id", default=None)
    parser.add_argument("--topic", default=None)
    parser.add_argument("--max-sources", type=int, default=None)
    parser.add_argument("--model", default=DEFAULT_EMBEDDING_MODEL)
    parser.add_argument("--dimensions", type=int, default=DEFAULT_EMBEDDING_DIMENSIONS)
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--force", action="store_true")
    parser.add_argument(
        "--upload",
        action="store_true",
        help="Sync generated checkpoints to Supabase pgvector",
    )
    parser.add_argument(
        "--upload-only",
        action="store_true",
        help="Upload existing checkpoints without calling OpenAI",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List work without calling OpenAI or Supabase",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    if args.upload_only:
        args.upload = True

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

    available = [
        source for source in sources if paths.chunks_path_for(source.id).is_file()
    ]
    if args.source_id and not available:
        logging.error("No chunk artifact found for %s", args.source_id)
        return 2
    if args.dry_run:
        for source in available:
            logging.info(
                "[dry-run] %s: %s",
                source.id,
                paths.chunks_path_for(source.id),
            )
        print(
            f"Dry run: {len(available)} sources; model={args.model}; "
            f"dimensions={args.dimensions}; upload={args.upload}"
        )
        return 0

    provider: OpenAIEmbeddingProvider | None = None
    if not args.upload_only:
        try:
            provider = OpenAIEmbeddingProvider(
                os.getenv("OPENAI_API_KEY", ""),
                model=args.model,
                dimensions=args.dimensions,
                batch_size=args.batch_size,
            )
        except ValueError as exc:
            logging.error("%s", exc)
            return 2

    store: SupabaseVectorStore | None = None
    if args.upload:
        try:
            store = SupabaseVectorStore(
                os.getenv("SUPABASE_URL", ""),
                os.getenv("SUPABASE_SERVICE_ROLE_KEY", ""),
            )
        except ValueError as exc:
            logging.error("%s", exc)
            return 2

    counts: dict[str, int] = {}
    errors: dict[str, str] = {}
    for source in available:
        output_path = paths.embeddings_path_for(source.id)
        try:
            if args.upload_only:
                if not output_path.is_file():
                    raise FileNotFoundError(
                        f"Missing embedding checkpoint: {output_path}"
                    )
                records = read_embeddings(output_path)
            else:
                assert provider is not None
                records = embed_chunk_file(
                    paths.chunks_path_for(source.id),
                    output_path,
                    provider,
                    force=args.force,
                )
            if store is not None and records:
                upserted, pruned = store.sync_source(records)
                logging.info(
                    "%s: uploaded %d chunks, pruned %d stale chunks",
                    source.id,
                    upserted,
                    pruned,
                )
            counts[source.id] = len(records)
        except Exception as exc:  # noqa: BLE001 - continue other sources
            errors[source.id] = f"{type(exc).__name__}: {exc}"
            logging.error("%s: %s", source.id, exc)

    report = write_embedding_report(
        source_counts=counts,
        errors=errors,
        model=args.model,
        dimensions=args.dimensions,
        report_path=paths.reports / "embedding_report.json",
    )
    print(
        f"Embedding complete: {sum(counts.values())} chunks from "
        f"{len(counts)} sources ({len(errors)} errors); report: {report}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
