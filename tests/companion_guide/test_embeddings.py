"""Tests for embedding batching and checkpoint validation."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from companion_guide.embeddings import (
    OpenAIEmbeddingProvider,
    embed_chunks,
    read_embeddings,
    write_embeddings,
)
from companion_guide.rag_models import ChunkRecord


def make_chunk(index: int) -> ChunkRecord:
    return ChunkRecord(
        chunk_id=f"chunk-{index}",
        source_id="source",
        chunk_index=index,
        title="Title",
        canonical_url="https://example.org",
        publisher="Publisher",
        topics=["emotional_validation"],
        intended_use="general_support",
        authority_tier="primary",
        language="en",
        content=f"content {index}",
        token_count=2,
        content_sha256=f"hash-{index}",
        source_checksum_sha256="source-hash",
    )


class FakeEmbeddings:
    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def create(self, *, model: str, input: list[str], dimensions: int):
        self.calls.append(input)
        data = [
            SimpleNamespace(index=index, embedding=[float(index)] * dimensions)
            for index, _ in enumerate(input)
        ]
        return SimpleNamespace(data=list(reversed(data)))


def test_openai_provider_batches_and_restores_order() -> None:
    embeddings = FakeEmbeddings()
    client = SimpleNamespace(embeddings=embeddings)
    provider = OpenAIEmbeddingProvider(
        "test-key",
        dimensions=3,
        batch_size=2,
        client=client,
    )
    vectors = provider.embed(["a", "b", "c"])
    assert embeddings.calls == [["a", "b"], ["c"]]
    assert vectors == [[0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [0.0, 0.0, 0.0]]


def test_embedding_checkpoint_round_trip(tmp_path) -> None:
    provider = OpenAIEmbeddingProvider(
        "test-key",
        dimensions=2,
        client=SimpleNamespace(embeddings=FakeEmbeddings()),
    )
    records = embed_chunks([make_chunk(0), make_chunk(1)], provider)
    path = write_embeddings(records, tmp_path / "embeddings.jsonl")
    assert read_embeddings(path) == records


def test_empty_api_key_rejected() -> None:
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        OpenAIEmbeddingProvider("")
