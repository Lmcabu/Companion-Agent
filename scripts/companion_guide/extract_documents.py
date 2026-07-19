#!/usr/bin/env python3
"""Extract text/Markdown from downloaded Companion Guide sources."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from companion_guide.extract import run_extract  # noqa: E402
from companion_guide.models import ManifestError, load_manifest  # noqa: E402
from companion_guide.paths import DEFAULT_MANIFEST, CorpusPaths  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extract Companion Guide documents into markdown + text."
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--data-root", type=Path, default=None)
    parser.add_argument("--source-id", type=str, default=None)
    parser.add_argument("--topic", type=str, default=None)
    parser.add_argument(
        "--enabled-only",
        action=argparse.BooleanOptionalAction,
        default=True,
    )
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--max-sources", type=int, default=None)
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(levelname)s %(name)s: %(message)s",
    )

    paths = CorpusPaths(args.data_root)
    paths.ensure()

    try:
        manifest = load_manifest(args.manifest)
        sources = manifest.filter(
            source_id=args.source_id,
            topic=args.topic,
            enabled_only=args.enabled_only,
            max_sources=args.max_sources,
        )
    except ManifestError as exc:
        logging.error("%s", exc)
        return 2

    results = run_extract(sources, paths, force=args.force)
    ok = sum(1 for r in results if not r.rejected)
    failed = sum(1 for r in results if r.rejected)
    print(f"Extract complete: {ok} ok / {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
