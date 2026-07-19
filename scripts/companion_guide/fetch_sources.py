#!/usr/bin/env python3
"""Fetch Companion Guide sources from the YAML manifest."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Allow running from repo root without installing the package.
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from companion_guide.fetch import (  # noqa: E402
    DEFAULT_TIMEOUT_SEC,
    DEFAULT_USER_AGENT,
    run_fetch,
    write_acquisition_report,
)
from companion_guide.models import ManifestError, load_manifest  # noqa: E402
from companion_guide.paths import DEFAULT_MANIFEST, CorpusPaths  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fetch Companion Guide corpus sources (Phase 1 acquisition)."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST,
        help="Path to source_manifest.yaml",
    )
    parser.add_argument("--data-root", type=Path, default=None)
    parser.add_argument("--source-id", type=str, default=None)
    parser.add_argument("--topic", type=str, default=None)
    parser.add_argument(
        "--enabled-only",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Fetch only enabled sources (default: true)",
    )
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--max-sources", type=int, default=None)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SEC)
    parser.add_argument("--user-agent", type=str, default=DEFAULT_USER_AGENT)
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

    if not sources:
        logging.warning("No sources matched the given filters.")
        return 0

    records = run_fetch(
        sources,
        paths,
        force=args.force,
        dry_run=args.dry_run,
        timeout=args.timeout,
        user_agent=args.user_agent,
    )
    report_path = write_acquisition_report(
        records, paths.reports / "acquisition_report.json"
    )

    success = sum(1 for r in records if r.status in {"success", "skipped", "dry_run"})
    errors = sum(1 for r in records if r.status in {"error", "rejected"})
    print(f"Fetch complete: {success} ok / {errors} failed (report: {report_path})")
    return 1 if errors and not args.dry_run else 0


if __name__ == "__main__":
    raise SystemExit(main())
