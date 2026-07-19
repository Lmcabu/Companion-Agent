"""Batch embedding generation with retryable OpenAI calls and local checkpoints."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Protocol

from companion_guide.chunk import DEFAULT_EMBEDDING_MODEL, read_chunks
from companion_guide.models import utc_now_iso
from companion_guide.rag_models import ChunkRecord, EmbeddedChunk

logger = logging.getLogger(__name__)

DEFAULT_EMBEDDING_DIMENSIONS = 1536
DEFAULT_BATCH_SIZE = 64
DEFAULT_MAX_RETRIES = 3


class EmbeddingProvider(Protocol):
    """Provider interface used by ingestion and retrieval."""

    @property
    def model(self) -> str: ...

    @property
    def dimensions(self) -> int: ...

    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


class OpenAIEmbeddingProvider:
    """OpenAI embedding client with bounded batches and exponential backoff."""

    def __init__(
        self,
        api_key: str,
        *,
        model: str = DEFAULT_EMBEDDING_MODEL,
        dimensions: int = DEFAULT_EMBEDDING_DIMENSIONS,
        batch_size: int = DEFAULT_BATCH_SIZE,
        max_retries: int = DEFAULT_MAX_RETRIES,
        client: Any | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required for embedding generation")
        if batch_size < 1:
            raise ValueError("batch_size must be >= 1")
        self._model = model
        self._dimensions = dimensions
        self._batch_size = batch_size
        self._max_retries = max_retries
        self._sleep = sleep
        if client is None:
            from openai import OpenAI

            client = OpenAI(api_key=api_key)
        self._client = client

    @property
    def model(self) -> str:
        return self._model

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def _embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        last_error: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.embeddings.create(
                    model=self._model,
                    input=list(texts),
                    dimensions=self._dimensions,
                )
                ordered = sorted(response.data, key=lambda item: item.index)
                vectors = [list(item.embedding) for item in ordered]
                if len(vectors) != len(texts):
                    raise RuntimeError(
                        f"Embedding count mismatch: {len(vectors)} != {len(texts)}"
                    )
                if any(len(vector) != self._dimensions for vector in vectors):
                    raise RuntimeError(
                        f"Embedding dimension mismatch; expected {self._dimensions}"
                    )
                return vectors
            except Exception as exc:  # noqa: BLE001 - provider exceptions vary
                last_error = exc
                if attempt >= self._max_retries:
                    break
                delay = 1.5 * (2**attempt)
                logger.warning(
                    "Embedding attempt %d/%d failed (%s); retrying in %.1fs",
                    attempt + 1,
                    self._max_retries + 1,
                    exc,
                    delay,
                )
                self._sleep(delay)
        raise RuntimeError(f"Embedding request failed: {last_error}") from last_error

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed texts in stable input order."""
        if not texts:
            return []
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            vectors.extend(self._embed_batch(texts[start : start + self._batch_size]))
        return vectors


def embed_chunks(
    chunks: list[ChunkRecord],
    provider: EmbeddingProvider,
) -> list[EmbeddedChunk]:
    """Embed chunks and bind each vector to its provenance record."""
    vectors = provider.embed([chunk.content for chunk in chunks])
    if len(vectors) != len(chunks):
        raise RuntimeError("Provider returned a different number of embeddings")
    return [
        EmbeddedChunk(
            chunk=chunk,
            embedding_model=provider.model,
            embedding_dimensions=provider.dimensions,
            embedding=vector,
        )
        for chunk, vector in zip(chunks, vectors, strict=True)
    ]


def write_embeddings(records: list[EmbeddedChunk], path: Path) -> Path:
    """Write embedding checkpoint JSONL for idempotent database uploads."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(record.model_dump_json() + "\n")
    return path


def read_embeddings(path: Path) -> list[EmbeddedChunk]:
    """Read and validate an embedding checkpoint."""
    records: list[EmbeddedChunk] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                records.append(EmbeddedChunk.model_validate_json(line))
            except Exception as exc:
                raise ValueError(
                    f"Invalid embedding at {path}:{line_number}: {exc}"
                ) from exc
    return records


def embed_chunk_file(
    chunk_path: Path,
    output_path: Path,
    provider: EmbeddingProvider,
    *,
    force: bool = False,
) -> list[EmbeddedChunk]:
    """Embed one chunk JSONL artifact, reusing a valid checkpoint by default."""
    if output_path.is_file() and not force:
        existing = read_embeddings(output_path)
        if existing and all(
            item.embedding_model == provider.model
            and item.embedding_dimensions == provider.dimensions
            for item in existing
        ):
            return existing
    chunks = read_chunks(chunk_path)
    records = embed_chunks(chunks, provider)
    write_embeddings(records, output_path)
    return records


def write_embedding_report(
    *,
    source_counts: dict[str, int],
    errors: dict[str, str],
    model: str,
    dimensions: int,
    report_path: Path,
) -> Path:
    """Write a summary without exposing vectors or credentials."""
    payload = {
        "generated_at": utc_now_iso(),
        "model": model,
        "dimensions": dimensions,
        "source_count": len(source_counts),
        "embedding_count": sum(source_counts.values()),
        "sources": source_counts,
        "errors": errors,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report_path
