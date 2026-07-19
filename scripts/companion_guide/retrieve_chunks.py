#!/usr/bin/env python3
"""Manually inspect safety-filtered Companion Guide retrieval results."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from companion_guide.embeddings import (  # noqa: E402
    DEFAULT_EMBEDDING_DIMENSIONS,
    OpenAIEmbeddingProvider,
)
from companion_guide.rag_models import RetrievalMode  # noqa: E402
from companion_guide.retrieval import (  # noqa: E402
    CompanionGuideRetriever,
    SupabaseVectorStore,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Retrieve Companion Guide chunks without generating an answer."
    )
    parser.add_argument("query")
    parser.add_argument(
        "--mode",
        choices=[mode.value for mode in RetrievalMode],
        default=RetrievalMode.ordinary.value,
    )
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--threshold", type=float, default=0.2)
    parser.add_argument("--model", default="text-embedding-3-small")
    parser.add_argument("--dimensions", type=int, default=DEFAULT_EMBEDDING_DIMENSIONS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        provider = OpenAIEmbeddingProvider(
            os.getenv("OPENAI_API_KEY", ""),
            model=args.model,
            dimensions=args.dimensions,
        )
        store = SupabaseVectorStore(
            os.getenv("SUPABASE_URL", ""),
            os.getenv("SUPABASE_SERVICE_ROLE_KEY", ""),
        )
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    retriever = CompanionGuideRetriever(provider, store)
    hits = retriever.retrieve(
        args.query,
        mode=RetrievalMode(args.mode),
        limit=args.limit,
        similarity_threshold=args.threshold,
    )
    if not hits:
        print("No permitted results met the similarity threshold.")
        return 0
    for index, hit in enumerate(hits, start=1):
        excerpt = " ".join(hit.content.split())
        if len(excerpt) > 350:
            excerpt = excerpt[:349] + "…"
        location = f" page {hit.page_number}" if hit.page_number else ""
        print(
            f"{index}. [{hit.similarity:.3f}] {hit.title}{location}\n"
            f"   source={hit.source_id} use={hit.intended_use}\n"
            f"   {hit.canonical_url}\n"
            f"   {excerpt}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
