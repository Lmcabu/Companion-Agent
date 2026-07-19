"""Tests for deterministic token-aware chunking."""

from __future__ import annotations

from pathlib import Path

from companion_guide.chunk import (
    CharacterTokenizer,
    chunk_document,
    chunk_source,
    read_chunks,
    split_markdown_sections,
)
from companion_guide.extract import extract_source
from companion_guide.models import load_manifest
from companion_guide.paths import CorpusPaths


def test_split_markdown_tracks_pdf_pages() -> None:
    sections = split_markdown_sections(
        "# Title\n\nIntro\n\n## Page 1\n\nFirst\n\n### Detail\n\nMore\n\n"
        "## Page 2\n\nSecond"
    )
    assert [section.page_number for section in sections] == [None, 1, 1, 2]
    assert sections[2].heading == "Detail"


def test_chunks_are_bounded_overlapping_and_deterministic(
    sample_manifest_path: Path,
    tmp_corpus: CorpusPaths,
    sample_html: str,
) -> None:
    manifest = load_manifest(sample_manifest_path)
    source = next(s for s in manifest.sources if s.id == "who_stress_qa")
    (tmp_corpus.raw_html / "who_stress_qa.html").write_text(
        sample_html.replace(
            "A securely attached partner",
            "A securely attached partner " * 30,
        ),
        encoding="utf-8",
    )
    extracted = extract_source(source, tmp_corpus, force=True)
    tokenizer = CharacterTokenizer()
    first = chunk_document(
        source,
        extracted.metadata,
        extracted.markdown,
        tokenizer=tokenizer,
        max_tokens=100,
        overlap_tokens=20,
    )
    second = chunk_document(
        source,
        extracted.metadata,
        extracted.markdown,
        tokenizer=tokenizer,
        max_tokens=100,
        overlap_tokens=20,
    )
    assert len(first) > 1
    assert [chunk.chunk_id for chunk in first] == [chunk.chunk_id for chunk in second]
    assert all(chunk.token_count <= 100 for chunk in first)
    assert [chunk.chunk_index for chunk in first] == list(range(len(first)))


def test_chunk_source_writes_jsonl(
    sample_manifest_path: Path,
    tmp_corpus: CorpusPaths,
    sample_html: str,
) -> None:
    manifest = load_manifest(sample_manifest_path)
    source = next(s for s in manifest.sources if s.id == "who_stress_qa")
    (tmp_corpus.raw_html / "who_stress_qa.html").write_text(
        sample_html, encoding="utf-8"
    )
    extract_source(source, tmp_corpus, force=True)
    records = chunk_source(
        source,
        tmp_corpus,
        tokenizer=CharacterTokenizer(),
        max_tokens=200,
        overlap_tokens=20,
        force=True,
    )
    path = tmp_corpus.chunks_path_for(source.id)
    assert path.is_file()
    assert read_chunks(path) == records
