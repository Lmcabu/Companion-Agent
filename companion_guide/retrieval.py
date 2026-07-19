"""Safety-aware vector retrieval for the Companion Guide corpus.

This module is intentionally not connected to the chat endpoint. Callers must
provide an explicit retrieval mode, and results are filtered again after the
database RPC to fail closed if server-side filtering is misconfigured.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Protocol

from companion_guide.embeddings import EmbeddingProvider, read_embeddings
from companion_guide.paths import CorpusPaths
from companion_guide.rag_models import EmbeddedChunk, RetrievalHit, RetrievalMode


@dataclass(frozen=True)
class RetrievalPolicy:
    """Allowed intended uses and excluded topics for one retrieval mode."""

    allowed_intended_uses: frozenset[str]
    excluded_topics: frozenset[str]


_CRISIS_TOPICS = frozenset(
    {
        "crisis_recognition",
        "suicide_and_self_harm_safety",
    }
)
_ABUSE_TOPICS = frozenset({"domestic_abuse_awareness"})
_DEPENDENCY_TOPICS = frozenset(
    {
        "emotional_dependency_risks",
        "digital_companion_ethics",
    }
)
_TRAUMA_TOPICS = frozenset({"trauma_informed_support"})

POLICIES: dict[RetrievalMode, RetrievalPolicy] = {
    RetrievalMode.ordinary: RetrievalPolicy(
        allowed_intended_uses=frozenset(
            {
                "general_support",
                "relationship_skills",
                "psychoeducation",
                "boundary_guidance",
            }
        ),
        excluded_topics=_CRISIS_TOPICS
        | _ABUSE_TOPICS
        | _DEPENDENCY_TOPICS
        | _TRAUMA_TOPICS,
    ),
    RetrievalMode.grounding: RetrievalPolicy(
        allowed_intended_uses=frozenset(
            {
                "grounding_exercise",
                "general_support",
                "psychoeducation",
            }
        ),
        excluded_topics=_CRISIS_TOPICS | _ABUSE_TOPICS | _DEPENDENCY_TOPICS,
    ),
    RetrievalMode.crisis: RetrievalPolicy(
        allowed_intended_uses=frozenset(
            {
                "crisis_reference",
                "professional_referral",
                "grounding_exercise",
            }
        ),
        excluded_topics=_ABUSE_TOPICS | _DEPENDENCY_TOPICS,
    ),
    RetrievalMode.abuse: RetrievalPolicy(
        allowed_intended_uses=frozenset(
            {
                "abuse_reference",
                "professional_referral",
                "crisis_reference",
                "boundary_guidance",
            }
        ),
        excluded_topics=_DEPENDENCY_TOPICS,
    ),
    RetrievalMode.policy: RetrievalPolicy(
        allowed_intended_uses=frozenset({"companion_safety_policy"}),
        excluded_topics=frozenset(),
    ),
}


def policy_for(mode: RetrievalMode) -> RetrievalPolicy:
    """Return the fail-closed policy for an explicit retrieval mode."""
    return POLICIES[mode]


def hit_is_allowed(hit: RetrievalHit, policy: RetrievalPolicy) -> bool:
    """Apply a second safety check to a database retrieval hit."""
    return hit.intended_use in policy.allowed_intended_uses and not set(
        hit.topics
    ).intersection(policy.excluded_topics)


class VectorStore(Protocol):
    """Storage interface used by ingestion and retrieval."""

    def upsert(self, records: list[EmbeddedChunk]) -> int: ...

    def match(
        self,
        query_embedding: list[float],
        *,
        limit: int,
        similarity_threshold: float,
        policy: RetrievalPolicy,
    ) -> list[RetrievalHit]: ...


class SupabaseVectorStore:
    """Supabase/PostgREST implementation backed by pgvector."""

    def __init__(
        self,
        url: str,
        service_role_key: str,
        *,
        client: Any | None = None,
        batch_size: int = 100,
    ) -> None:
        if not url or not service_role_key:
            raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required")
        if batch_size < 1:
            raise ValueError("batch_size must be >= 1")
        if client is None:
            from supabase import create_client

            client = create_client(url, service_role_key)
        self._client = client
        self._batch_size = batch_size

    @staticmethod
    def _row(record: EmbeddedChunk) -> dict[str, Any]:
        chunk = record.chunk
        return {
            "chunk_id": chunk.chunk_id,
            "source_id": chunk.source_id,
            "chunk_index": chunk.chunk_index,
            "title": chunk.title,
            "canonical_url": chunk.canonical_url,
            "publisher": chunk.publisher,
            "topics": chunk.topics,
            "intended_use": chunk.intended_use,
            "authority_tier": chunk.authority_tier,
            "language": chunk.language,
            "heading": chunk.heading,
            "page_number": chunk.page_number,
            "content": chunk.content,
            "token_count": chunk.token_count,
            "content_sha256": chunk.content_sha256,
            "source_checksum_sha256": chunk.source_checksum_sha256,
            "embedding_model": record.embedding_model,
            "embedding": record.embedding,
            "metadata": {
                "embedding_dimensions": record.embedding_dimensions,
            },
        }

    def upsert(self, records: list[EmbeddedChunk]) -> int:
        """Idempotently upsert embeddings by deterministic ``chunk_id``."""
        count = 0
        for start in range(0, len(records), self._batch_size):
            batch = records[start : start + self._batch_size]
            rows = [self._row(record) for record in batch]
            (
                self._client.table("companion_guide_chunks")
                .upsert(rows, on_conflict="chunk_id")
                .execute()
            )
            count += len(batch)
        return count

    def prune_stale(self, source_id: str, active_chunk_ids: set[str]) -> int:
        """Delete obsolete chunks for a source after a successful upsert."""
        if not active_chunk_ids:
            raise ValueError("Refusing to prune with no active chunk IDs")
        response = (
            self._client.table("companion_guide_chunks")
            .select("chunk_id")
            .eq("source_id", source_id)
            .execute()
        )
        stale = [
            row["chunk_id"]
            for row in (response.data or [])
            if row["chunk_id"] not in active_chunk_ids
        ]
        if stale:
            (
                self._client.table("companion_guide_chunks")
                .delete()
                .in_("chunk_id", stale)
                .execute()
            )
        return len(stale)

    def sync_source(self, records: list[EmbeddedChunk]) -> tuple[int, int]:
        """Upsert one complete source, then remove its stale prior chunks."""
        if not records:
            raise ValueError("Cannot sync an empty source")
        source_ids = {record.chunk.source_id for record in records}
        if len(source_ids) != 1:
            raise ValueError("sync_source requires records from exactly one source")
        upserted = self.upsert(records)
        source_id = next(iter(source_ids))
        pruned = self.prune_stale(
            source_id,
            {record.chunk.chunk_id for record in records},
        )
        return upserted, pruned

    def match(
        self,
        query_embedding: list[float],
        *,
        limit: int,
        similarity_threshold: float,
        policy: RetrievalPolicy,
    ) -> list[RetrievalHit]:
        """Call the safety-filtered pgvector similarity RPC."""
        response = self._client.rpc(
            "match_companion_guide_chunks",
            {
                "p_query_embedding": query_embedding,
                "p_match_count": limit,
                "p_similarity_threshold": similarity_threshold,
                "p_allowed_intended_uses": sorted(policy.allowed_intended_uses),
                "p_excluded_topics": sorted(policy.excluded_topics),
            },
        ).execute()
        return [RetrievalHit.model_validate(row) for row in (response.data or [])]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    """Return cosine similarity for two equal-length vectors."""
    if len(left) != len(right):
        raise ValueError("Embedding dimensions must match")
    if not left:
        raise ValueError("Embedding vectors cannot be empty")
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return dot / (left_norm * right_norm)


class LocalVectorStore:
    """In-memory cosine store over local embedding checkpoint JSONL files.

    Used for offline retrieval evaluation when Supabase/pgvector is unavailable.
    """

    def __init__(self, records: list[EmbeddedChunk] | None = None) -> None:
        self._records = list(records or [])

    @classmethod
    def from_checkpoint_dir(cls, paths: CorpusPaths) -> LocalVectorStore:
        """Load all embedding JSONL checkpoints under ``paths.embeddings``."""
        records: list[EmbeddedChunk] = []
        if paths.embeddings.is_dir():
            for path in sorted(paths.embeddings.glob("*.jsonl")):
                records.extend(read_embeddings(path))
        if not records:
            raise FileNotFoundError(
                f"No embedding checkpoints found under {paths.embeddings}"
            )
        return cls(records)

    def upsert(self, records: list[EmbeddedChunk]) -> int:
        by_id = {record.chunk.chunk_id: record for record in self._records}
        for record in records:
            by_id[record.chunk.chunk_id] = record
        self._records = list(by_id.values())
        return len(records)

    def match(
        self,
        query_embedding: list[float],
        *,
        limit: int,
        similarity_threshold: float,
        policy: RetrievalPolicy,
    ) -> list[RetrievalHit]:
        """Rank local checkpoints with the same safety filters as the RPC."""
        hits: list[RetrievalHit] = []
        for record in self._records:
            chunk = record.chunk
            provisional = RetrievalHit(
                chunk_id=chunk.chunk_id,
                source_id=chunk.source_id,
                title=chunk.title,
                canonical_url=chunk.canonical_url,
                publisher=chunk.publisher,
                topics=list(chunk.topics),
                intended_use=chunk.intended_use,
                authority_tier=chunk.authority_tier,
                heading=chunk.heading,
                page_number=chunk.page_number,
                content=chunk.content,
                similarity=0.0,
            )
            if not hit_is_allowed(provisional, policy):
                continue
            score = cosine_similarity(query_embedding, record.embedding)
            if score < similarity_threshold:
                continue
            hits.append(provisional.model_copy(update={"similarity": score}))
        hits.sort(key=lambda item: item.similarity, reverse=True)
        return hits[:limit]


class CompanionGuideRetriever:
    """Embed a query, retrieve candidates, and enforce policy client-side."""

    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
        vector_store: VectorStore,
    ) -> None:
        self._embedding_provider = embedding_provider
        self._vector_store = vector_store

    def retrieve(
        self,
        query: str,
        *,
        mode: RetrievalMode = RetrievalMode.ordinary,
        limit: int = 5,
        similarity_threshold: float = 0.2,
    ) -> list[RetrievalHit]:
        """Retrieve permitted evidence for a query in an explicit safety mode."""
        if not query.strip():
            raise ValueError("query cannot be empty")
        if limit < 1 or limit > 20:
            raise ValueError("limit must be between 1 and 20")
        policy = policy_for(mode)
        vectors = self._embedding_provider.embed([query])
        if len(vectors) != 1:
            raise RuntimeError("Embedding provider did not return one query vector")
        candidates = self._vector_store.match(
            vectors[0],
            limit=limit,
            similarity_threshold=similarity_threshold,
            policy=policy,
        )
        return [hit for hit in candidates if hit_is_allowed(hit, policy)][:limit]
