#!/usr/bin/env python3
"""Validate the Companion Guide corpus and write human/machine reports."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from companion_guide.models import ManifestError  # noqa: E402
from companion_guide.paths import DEFAULT_MANIFEST, CorpusPaths  # noqa: E402
from companion_guide.validate import (  # noqa: E402
    run_validation,
    write_validation_reports,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate Companion Guide corpus quality and completeness."
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--data-root", type=Path, default=None)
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
    try:
        report = run_validation(args.manifest, paths)
    except ManifestError as exc:
        logging.error("%s", exc)
        return 2

    json_path, md_path = write_validation_reports(report, paths)
    print(
        f"Validation complete: {report.error_count} errors, "
        f"{report.warning_count} warnings"
    )
    print(f"JSON: {json_path}")
    print(f"Markdown: {md_path}")
    return 1 if report.error_count else 0


if __name__ == "__main__":
    raise SystemExit(main())
