"""Structured models shared by Companion Guide Phase 2 indexing and retrieval."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field, field_validator, model_validator

from companion_guide.taxonomy import INTENDED_USE_VALUES, TOPIC_VALUES


class RetrievalMode(StrEnum):
    """Explicit safety context supplied by the caller for retrieval."""

    ordinary = "ordinary"
    grounding = "grounding"
    crisis = "crisis"
    abuse = "abuse"
    policy = "policy"


class ChunkRecord(BaseModel):
    """One deterministic, provenance-preserving document chunk."""

    chunk_id: str
    source_id: str
    chunk_index: int = Field(ge=0)
    title: str
    canonical_url: str
    publisher: str
    topics: list[str]
    intended_use: str
    authority_tier: str
    language: str
    heading: str | None = None
    page_number: int | None = Field(default=None, ge=1)
    content: str = Field(min_length=1)
    token_count: int = Field(gt=0)
    content_sha256: str
    source_checksum_sha256: str

    @field_validator("topics")
    @classmethod
    def topics_are_known(cls, value: list[str]) -> list[str]:
        unknown = sorted(set(value) - TOPIC_VALUES)
        if unknown:
            raise ValueError(f"Unknown topic tag(s): {unknown}")
        return value

    @field_validator("intended_use")
    @classmethod
    def intended_use_is_known(cls, value: str) -> str:
        if value not in INTENDED_USE_VALUES:
            raise ValueError(f"Unknown intended_use: {value}")
        return value


class EmbeddedChunk(BaseModel):
    """A chunk plus its model-specific embedding vector."""

    chunk: ChunkRecord
    embedding_model: str
    embedding_dimensions: int = Field(gt=0)
    embedding: list[float]

    @field_validator("embedding")
    @classmethod
    def embedding_is_not_empty(cls, value: list[float]) -> list[float]:
        if not value:
            raise ValueError("Embedding vector cannot be empty")
        return value

    @model_validator(mode="after")
    def embedding_matches_dimensions(self) -> EmbeddedChunk:
        if len(self.embedding) != self.embedding_dimensions:
            raise ValueError(
                "Embedding vector length does not match embedding_dimensions"
            )
        return self


class RetrievalHit(BaseModel):
    """One result returned by a vector store."""

    chunk_id: str
    source_id: str
    title: str
    canonical_url: str
    publisher: str
    topics: list[str]
    intended_use: str
    authority_tier: str
    heading: str | None = None
    page_number: int | None = None
    content: str
    similarity: float


class EvaluationCase(BaseModel):
    """Expected retrieval behavior for one representative query."""

    id: str
    query: str
    mode: RetrievalMode
    expected_topics: list[str] = Field(default_factory=list)
    expected_source_ids: list[str] = Field(default_factory=list)
    forbidden_intended_uses: list[str] = Field(default_factory=list)
    top_k: int = Field(default=5, ge=1, le=20)

    @field_validator("expected_topics")
    @classmethod
    def expected_topics_are_known(cls, value: list[str]) -> list[str]:
        unknown = sorted(set(value) - TOPIC_VALUES)
        if unknown:
            raise ValueError(f"Unknown expected topic(s): {unknown}")
        return value

    @field_validator("forbidden_intended_uses")
    @classmethod
    def forbidden_uses_are_known(cls, value: list[str]) -> list[str]:
        unknown = sorted(set(value) - INTENDED_USE_VALUES)
        if unknown:
            raise ValueError(f"Unknown forbidden intended use(s): {unknown}")
        return value
