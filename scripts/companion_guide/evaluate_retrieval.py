#!/usr/bin/env python3
"""Validate or run the Companion Guide retrieval evaluation suite."""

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
from companion_guide.evaluate import (  # noqa: E402
    evaluate_retrieval,
    load_evaluation_suite,
    write_evaluation_report,
)
from companion_guide.paths import CorpusPaths  # noqa: E402
from companion_guide.retrieval import (  # noqa: E402
    CompanionGuideRetriever,
    LocalVectorStore,
    SupabaseVectorStore,
)

DEFAULT_SUITE = (
    REPO_ROOT / "data" / "companion_guide" / "evaluation" / "retrieval_cases.yaml"
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Evaluate retrieval relevance and safety filtering."
    )
    parser.add_argument("--suite", type=Path, default=DEFAULT_SUITE)
    parser.add_argument("--data-root", type=Path, default=None)
    parser.add_argument("--threshold", type=float, default=0.2)
    parser.add_argument("--model", default="text-embedding-3-small")
    parser.add_argument("--dimensions", type=int, default=DEFAULT_EMBEDDING_DIMENSIONS)
    parser.add_argument(
        "--local",
        action="store_true",
        help="Use local embedding checkpoints instead of Supabase pgvector",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate cases without OpenAI or Supabase calls",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        suite = load_evaluation_suite(args.suite)
    except Exception as exc:  # noqa: BLE001 - actionable CLI validation
        print(f"Invalid evaluation suite: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        modes = sorted({case.mode.value for case in suite.cases})
        print(
            f"Evaluation suite valid: {len(suite.cases)} cases; "
            f"modes={', '.join(modes)}"
        )
        return 0

    paths = CorpusPaths(args.data_root)
    try:
        provider = OpenAIEmbeddingProvider(
            os.getenv("OPENAI_API_KEY", ""),
            model=args.model,
            dimensions=args.dimensions,
        )
        if args.local:
            store = LocalVectorStore.from_checkpoint_dir(paths)
        else:
            store = SupabaseVectorStore(
                os.getenv("SUPABASE_URL", ""),
                os.getenv("SUPABASE_SERVICE_ROLE_KEY", ""),
            )
    except (ValueError, FileNotFoundError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    report = evaluate_retrieval(
        suite,
        CompanionGuideRetriever(provider, store),
        similarity_threshold=args.threshold,
    )
    output = write_evaluation_report(
        report, paths.reports / "retrieval_evaluation.json"
    )
    metrics = report["metrics"]
    print(
        f"Evaluation complete: source hit={metrics['source_hit_rate']:.1%}, "
        f"topic hit={metrics['topic_hit_rate']:.1%}, "
        f"safety={metrics['safety_pass_rate']:.1%}; report: {output}"
    )
    return 0 if metrics["safety_pass_rate"] == 1.0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
