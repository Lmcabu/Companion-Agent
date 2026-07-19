"""Tests for Companion Guide corpus validation reporting."""

from __future__ import annotations

import json
from pathlib import Path

from companion_guide.extract import extract_source
from companion_guide.models import load_manifest
from companion_guide.paths import CorpusPaths
from companion_guide.validate import (
    report_to_markdown,
    run_validation,
    write_validation_reports,
)


def test_validation_report_generation(
    sample_manifest_path: Path,
    tmp_corpus: CorpusPaths,
    sample_html: str,
    tiny_pdf_bytes: bytes,
) -> None:
    manifest = load_manifest(sample_manifest_path)
    html_source = next(s for s in manifest.sources if s.id == "who_stress_qa")
    pdf_source = next(s for s in manifest.sources if s.id == "nimh_stress_pdf")

    (tmp_corpus.raw_html / "who_stress_qa.html").write_text(
        sample_html, encoding="utf-8"
    )
    (tmp_corpus.raw_pdf / "nimh_stress_pdf.pdf").write_bytes(tiny_pdf_bytes)
    extract_source(html_source, tmp_corpus, force=True)
    extract_source(pdf_source, tmp_corpus, force=True)

    report = run_validation(sample_manifest_path, tmp_corpus)
    json_path, md_path = write_validation_reports(report, tmp_corpus)

    assert json_path.is_file()
    assert md_path.is_file()
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert "issues" in payload
    assert payload["enabled_count"] == 2
    md = md_path.read_text(encoding="utf-8")
    assert "Companion Guide Corpus Validation" in md
    assert report_to_markdown(report).startswith("# Companion Guide")


def test_validation_flags_missing_raw(
    sample_manifest_path: Path, tmp_corpus: CorpusPaths
) -> None:
    report = run_validation(sample_manifest_path, tmp_corpus)
    codes = {i.code for i in report.issues}
    assert "missing_raw" in codes
