"""Deterministic, token-aware chunking for extracted Companion Guide documents."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from companion_guide.hashing import sha256_text
from companion_guide.models import ExtractionMetadata, SourceRecord, utc_now_iso
from companion_guide.paths import CorpusPaths
from companion_guide.rag_models import ChunkRecord

DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"
DEFAULT_MAX_TOKENS = 500
DEFAULT_OVERLAP_TOKENS = 75
MIN_MAX_TOKENS = 30

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_PAGE_RE = re.compile(r"^Page\s+(\d+)$", re.IGNORECASE)


class Tokenizer(Protocol):
    """Small tokenizer interface used by the chunker."""

    def encode(self, text: str) -> list[int]: ...

    def decode(self, tokens: list[int]) -> str: ...


class TiktokenTokenizer:
    """OpenAI-compatible tokenizer loaded lazily from ``tiktoken``."""

    def __init__(self, model: str = DEFAULT_EMBEDDING_MODEL) -> None:
        try:
            import tiktoken
        except ImportError as exc:
            raise RuntimeError(
                "tiktoken is required for production chunking; install "
                "requirements-companion-guide.txt"
            ) from exc
        try:
            self._encoding = tiktoken.encoding_for_model(model)
        except KeyError:
            self._encoding = tiktoken.get_encoding("cl100k_base")

    def encode(self, text: str) -> list[int]:
        return self._encoding.encode(text)

    def decode(self, tokens: list[int]) -> str:
        return self._encoding.decode(tokens)


class CharacterTokenizer:
    """Deterministic test tokenizer; one Unicode code point per token."""

    def encode(self, text: str) -> list[int]:
        return [ord(character) for character in text]

    def decode(self, tokens: list[int]) -> str:
        return "".join(chr(token) for token in tokens)


@dataclass(frozen=True)
class MarkdownSection:
    """A heading and the body that follows it."""

    heading: str | None
    page_number: int | None
    body: str


def split_markdown_sections(markdown: str) -> list[MarkdownSection]:
    """Split Markdown by headings while carrying PDF page numbers forward."""
    sections: list[MarkdownSection] = []
    heading: str | None = None
    current_page: int | None = None
    body_lines: list[str] = []

    def flush() -> None:
        body = "\n".join(body_lines).strip()
        if body:
            sections.append(
                MarkdownSection(
                    heading=heading,
                    page_number=current_page,
                    body=body,
                )
            )

    for line in markdown.splitlines():
        match = _HEADING_RE.match(line)
        if not match:
            body_lines.append(line)
            continue

        flush()
        body_lines = []
        heading = match.group(2).strip()
        page_match = _PAGE_RE.match(heading)
        if page_match:
            current_page = int(page_match.group(1))

    flush()
    return sections


def _chunk_section(
    section: MarkdownSection,
    tokenizer: Tokenizer,
    *,
    max_tokens: int,
    overlap_tokens: int,
) -> list[tuple[str, int]]:
    heading_prefix = f"{section.heading}\n\n" if section.heading else ""
    prefix_tokens = tokenizer.encode(heading_prefix)
    body_tokens = tokenizer.encode(section.body)
    available = max_tokens - len(prefix_tokens)
    if available <= 0:
        raise ValueError(
            f"Heading exceeds max_tokens={max_tokens}: {section.heading!r}"
        )

    if len(body_tokens) <= available:
        content = f"{heading_prefix}{section.body}".strip()
        return [(content, len(prefix_tokens) + len(body_tokens))]

    step = available - overlap_tokens
    if step <= 0:
        raise ValueError("--overlap-tokens must be smaller than the body token budget")

    chunks: list[tuple[str, int]] = []
    start = 0
    while start < len(body_tokens):
        window = body_tokens[start : start + available]
        if not window:
            break
        content = f"{heading_prefix}{tokenizer.decode(window)}".strip()
        chunks.append((content, len(prefix_tokens) + len(window)))
        if start + available >= len(body_tokens):
            break
        start += step
    return chunks


def _pack_adjacent_chunks(
    chunks: list[tuple[MarkdownSection, str, int]],
    tokenizer: Tokenizer,
    *,
    max_tokens: int,
) -> list[tuple[MarkdownSection, str, int]]:
    """Pack short adjacent sections to avoid low-signal micro-chunks."""
    packed: list[tuple[MarkdownSection, str, int]] = []
    for section, content, _token_count in chunks:
        if not packed:
            packed.append((section, content, len(tokenizer.encode(content))))
            continue

        previous_section, previous_content, _ = packed[-1]
        combined_content = f"{previous_content}\n\n{content}"
        combined_count = len(tokenizer.encode(combined_content))
        if combined_count <= max_tokens:
            combined_page = (
                previous_section.page_number
                if previous_section.page_number == section.page_number
                else None
            )
            packed[-1] = (
                MarkdownSection(
                    heading=previous_section.heading,
                    page_number=combined_page,
                    body=combined_content,
                ),
                combined_content,
                combined_count,
            )
        else:
            packed.append((section, content, len(tokenizer.encode(content))))
    return packed


def chunk_document(
    source: SourceRecord,
    metadata: ExtractionMetadata,
    markdown: str,
    *,
    tokenizer: Tokenizer,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    overlap_tokens: int = DEFAULT_OVERLAP_TOKENS,
) -> list[ChunkRecord]:
    """Create deterministic chunks for one successfully extracted source."""
    if metadata.rejected or metadata.requires_ocr:
        return []
    if max_tokens < MIN_MAX_TOKENS:
        raise ValueError(f"max_tokens must be at least {MIN_MAX_TOKENS}")
    if overlap_tokens < 0:
        raise ValueError("overlap_tokens must be >= 0")
    if overlap_tokens >= max_tokens:
        raise ValueError("overlap_tokens must be smaller than max_tokens")

    raw_chunks: list[tuple[MarkdownSection, str, int]] = []
    for section in split_markdown_sections(markdown):
        for content, token_count in _chunk_section(
            section,
            tokenizer,
            max_tokens=max_tokens,
            overlap_tokens=overlap_tokens,
        ):
            raw_chunks.append((section, content, token_count))

    packed_chunks = _pack_adjacent_chunks(
        raw_chunks,
        tokenizer,
        max_tokens=max_tokens,
    )
    records: list[ChunkRecord] = []
    for index, (section, content, token_count) in enumerate(packed_chunks):
        content_hash = sha256_text(content)
        identity = f"{source.id}:{metadata.checksum_sha256}:{index}:{content_hash}"
        records.append(
            ChunkRecord(
                chunk_id=sha256_text(identity)[:32],
                source_id=source.id,
                chunk_index=index,
                title=source.title,
                canonical_url=source.primary_url(),
                publisher=source.publisher,
                topics=list(source.topics),
                intended_use=source.intended_use.value,
                authority_tier=source.authority_tier.value,
                language=source.language,
                heading=section.heading,
                page_number=section.page_number,
                content=content,
                token_count=token_count,
                content_sha256=content_hash,
                source_checksum_sha256=metadata.checksum_sha256,
            )
        )
    return records


def write_chunks(records: list[ChunkRecord], path: Path) -> Path:
    """Write one source's chunks as deterministic JSON Lines."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(record.model_dump_json() + "\n")
    return path


def read_chunks(path: Path) -> list[ChunkRecord]:
    """Read and validate a JSONL chunk artifact."""
    records: list[ChunkRecord] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                records.append(ChunkRecord.model_validate_json(line))
            except Exception as exc:
                raise ValueError(
                    f"Invalid chunk at {path}:{line_number}: {exc}"
                ) from exc
    return records


def chunk_source(
    source: SourceRecord,
    paths: CorpusPaths,
    *,
    tokenizer: Tokenizer,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    overlap_tokens: int = DEFAULT_OVERLAP_TOKENS,
    force: bool = False,
) -> list[ChunkRecord]:
    """Load extraction artifacts, chunk one source, and write its JSONL file."""
    metadata_path = paths.metadata_path_for(source.id)
    markdown_path = paths.markdown_path_for(source.id)
    output_path = paths.chunks_path_for(source.id)
    if output_path.is_file() and not force:
        return read_chunks(output_path)
    if not metadata_path.is_file() or not markdown_path.is_file():
        raise FileNotFoundError(
            f"Missing extraction artifacts for {source.id}; run extraction first"
        )

    metadata = ExtractionMetadata.model_validate_json(
        metadata_path.read_text(encoding="utf-8")
    )
    markdown = markdown_path.read_text(encoding="utf-8")
    records = chunk_document(
        source,
        metadata,
        markdown,
        tokenizer=tokenizer,
        max_tokens=max_tokens,
        overlap_tokens=overlap_tokens,
    )
    write_chunks(records, output_path)
    return records


def write_chunking_report(
    *,
    source_counts: dict[str, int],
    errors: dict[str, str],
    paths: CorpusPaths,
    max_tokens: int,
    overlap_tokens: int,
) -> Path:
    """Write a machine-readable summary of a chunking run."""
    report = {
        "generated_at": utc_now_iso(),
        "max_tokens": max_tokens,
        "overlap_tokens": overlap_tokens,
        "source_count": len(source_counts),
        "chunk_count": sum(source_counts.values()),
        "sources": source_counts,
        "errors": errors,
    }
    path = paths.reports / "chunking_report.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path
