"""Tests for Companion Guide PDF/HTML extraction."""

from __future__ import annotations

import json
from pathlib import Path

from companion_guide.extract import (
    extract_html,
    extract_pdf,
    extract_source,
    html_to_markdown,
)
from companion_guide.models import load_manifest
from companion_guide.paths import CorpusPaths


def test_html_extraction_prefers_main(sample_html: str) -> None:
    md = html_to_markdown(sample_html)
    assert "Secure Attachment Overview" in md
    assert "Validate feelings" in md
    assert "alert(" not in md
    assert "Site Nav" not in md


def test_successful_html_extraction_pipeline(
    sample_manifest_path: Path,
    tmp_corpus: CorpusPaths,
    sample_html: str,
) -> None:
    manifest = load_manifest(sample_manifest_path)
    source = next(s for s in manifest.sources if s.id == "who_stress_qa")
    raw = tmp_corpus.raw_html / "who_stress_qa.html"
    raw.write_text(sample_html, encoding="utf-8")

    result = extract_source(source, tmp_corpus, force=True)
    assert not result.rejected
    assert result.metadata.word_count > 5
    assert result.metadata.extraction_method == "beautifulsoup"
    assert (tmp_corpus.extracted_markdown / "who_stress_qa.md").is_file()
    assert (tmp_corpus.extracted_text / "who_stress_qa.txt").is_file()
    meta_path = tmp_corpus.metadata / "who_stress_qa.json"
    assert meta_path.is_file()
    payload = json.loads(meta_path.read_text(encoding="utf-8"))
    assert payload["source_id"] == "who_stress_qa"
    assert payload["checksum_sha256"]


def test_successful_pdf_extraction(
    sample_manifest_path: Path,
    tmp_corpus: CorpusPaths,
    tiny_pdf_bytes: bytes,
) -> None:
    manifest = load_manifest(sample_manifest_path)
    source = next(s for s in manifest.sources if s.id == "nimh_stress_pdf")
    raw = tmp_corpus.raw_pdf / "nimh_stress_pdf.pdf"
    raw.write_bytes(tiny_pdf_bytes)

    result = extract_source(source, tmp_corpus, force=True)
    assert not result.rejected
    assert result.metadata.page_count == 1
    assert result.metadata.extraction_method == "pypdf"
    assert "Page 1" in result.markdown
    assert "Hello companion guide" in result.text


def test_empty_pdf_marks_ocr_required(
    sample_manifest_path: Path,
    tmp_corpus: CorpusPaths,
    empty_pdf_bytes: bytes,
) -> None:
    manifest = load_manifest(sample_manifest_path)
    source = next(s for s in manifest.sources if s.id == "nimh_stress_pdf")
    raw = tmp_corpus.raw_pdf / "nimh_stress_pdf.pdf"
    raw.write_bytes(empty_pdf_bytes)

    result = extract_source(source, tmp_corpus, force=True)
    assert result.metadata.requires_ocr is True
    assert any("OCR" in w for w in result.metadata.warnings)


def test_malformed_pdf_rejected(
    sample_manifest_path: Path, tmp_corpus: CorpusPaths
) -> None:
    manifest = load_manifest(sample_manifest_path)
    source = next(s for s in manifest.sources if s.id == "nimh_stress_pdf")
    raw = tmp_corpus.raw_pdf / "nimh_stress_pdf.pdf"
    raw.write_bytes(b"this is not a pdf")

    result = extract_source(source, tmp_corpus, force=True)
    assert result.rejected is True
    assert result.metadata.rejected is True


def test_html_with_pdf_extension_rejected(
    sample_manifest_path: Path, tmp_corpus: CorpusPaths, sample_html: str
) -> None:
    manifest = load_manifest(sample_manifest_path)
    source = next(s for s in manifest.sources if s.id == "nimh_stress_pdf")
    raw = tmp_corpus.raw_pdf / "nimh_stress_pdf.pdf"
    raw.write_text(sample_html, encoding="utf-8")

    result = extract_source(source, tmp_corpus, force=True)
    assert result.rejected is True


def test_extract_pdf_direct(tiny_pdf_bytes: bytes, tmp_path: Path) -> None:
    path = tmp_path / "t.pdf"
    path.write_bytes(tiny_pdf_bytes)
    markdown, plain, info = extract_pdf(path)
    assert info["page_count"] == 1
    assert "Hello" in plain
    assert markdown


def test_extract_html_direct(sample_html: str, tmp_path: Path) -> None:
    path = tmp_path / "t.html"
    path.write_text(sample_html, encoding="utf-8")
    markdown, plain, info = extract_html(path)
    assert "Validate feelings" in plain
    assert info["extraction_method"] == "beautifulsoup"
