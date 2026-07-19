"""Tests for fail-closed Companion Guide retrieval policies."""

from __future__ import annotations

from types import SimpleNamespace

from companion_guide.rag_models import (
    ChunkRecord,
    EmbeddedChunk,
    RetrievalHit,
    RetrievalMode,
)
from companion_guide.retrieval import (
    CompanionGuideRetriever,
    LocalVectorStore,
    SupabaseVectorStore,
    cosine_similarity,
    hit_is_allowed,
    policy_for,
)


class FakeProvider:
    model = "fake"
    dimensions = 2

    def embed(self, texts):  # noqa: ANN001
        return [[0.1, 0.2] for _ in texts]


class FakeStore:
    def __init__(self, hits: list[RetrievalHit]) -> None:
        self.hits = hits
        self.policy = None

    def upsert(self, records):  # noqa: ANN001
        return len(records)

    def match(
        self,
        query_embedding,
        *,
        limit,
        similarity_threshold,
        policy,
    ):  # noqa: ANN001
        self.policy = policy
        return self.hits[:limit]


def hit(
    *,
    intended_use: str,
    topics: list[str],
    chunk_id: str = "chunk",
) -> RetrievalHit:
    return RetrievalHit(
        chunk_id=chunk_id,
        source_id="source",
        title="Title",
        canonical_url="https://example.org",
        publisher="Publisher",
        topics=topics,
        intended_use=intended_use,
        authority_tier="primary",
        content="Evidence",
        similarity=0.9,
    )


def test_ordinary_mode_excludes_crisis_and_abuse() -> None:
    policy = policy_for(RetrievalMode.ordinary)
    assert not hit_is_allowed(
        hit(
            intended_use="crisis_reference",
            topics=["suicide_and_self_harm_safety"],
        ),
        policy,
    )
    assert not hit_is_allowed(
        hit(
            intended_use="relationship_skills",
            topics=["domestic_abuse_awareness"],
        ),
        policy,
    )
    assert hit_is_allowed(
        hit(
            intended_use="general_support",
            topics=["emotional_validation"],
        ),
        policy,
    )


def test_client_side_filter_rejects_unsafe_database_hit() -> None:
    unsafe = hit(
        intended_use="crisis_reference",
        topics=["suicide_and_self_harm_safety"],
        chunk_id="unsafe",
    )
    safe = hit(
        intended_use="general_support",
        topics=["emotional_validation"],
        chunk_id="safe",
    )
    retriever = CompanionGuideRetriever(FakeProvider(), FakeStore([unsafe, safe]))
    results = retriever.retrieve("I feel sad", mode=RetrievalMode.ordinary)
    assert [result.chunk_id for result in results] == ["safe"]


def test_crisis_mode_allows_crisis_reference() -> None:
    crisis = hit(
        intended_use="crisis_reference",
        topics=["crisis_recognition"],
    )
    retriever = CompanionGuideRetriever(FakeProvider(), FakeStore([crisis]))
    assert retriever.retrieve("not safe", mode=RetrievalMode.crisis) == [crisis]


def test_policy_mode_only_allows_safety_policy() -> None:
    policy = policy_for(RetrievalMode.policy)
    assert policy.allowed_intended_uses == frozenset({"companion_safety_policy"})


class FakeQuery:
    def __init__(self, client, data=None):  # noqa: ANN001
        self.client = client
        self.data = data or []

    def upsert(self, rows, *, on_conflict):  # noqa: ANN001
        self.client.upserted.extend(rows)
        self.client.on_conflict = on_conflict
        return self

    def select(self, columns):  # noqa: ANN001
        return FakeQuery(self.client, self.client.selected)

    def eq(self, column, value):  # noqa: ANN001
        return self

    def delete(self):
        self.client.deleting = True
        return self

    def in_(self, column, values):  # noqa: ANN001
        self.client.deleted.extend(values)
        return self

    def execute(self):
        return SimpleNamespace(data=self.data)


class FakeSupabaseClient:
    def __init__(self) -> None:
        self.upserted = []
        self.selected = []
        self.deleted = []
        self.deleting = False
        self.rpc_name = None
        self.rpc_params = None

    def table(self, name):  # noqa: ANN001
        assert name == "companion_guide_chunks"
        return FakeQuery(self)

    def rpc(self, name, params):  # noqa: ANN001
        self.rpc_name = name
        self.rpc_params = params
        return FakeQuery(
            self,
            [
                {
                    **hit(
                        intended_use="general_support",
                        topics=["emotional_validation"],
                    ).model_dump(),
                }
            ],
        )


def embedded(chunk_id: str = "active") -> EmbeddedChunk:
    return EmbeddedChunk(
        chunk=ChunkRecord(
            chunk_id=chunk_id,
            source_id="source",
            chunk_index=0,
            title="Title",
            canonical_url="https://example.org",
            publisher="Publisher",
            topics=["emotional_validation"],
            intended_use="general_support",
            authority_tier="primary",
            language="en",
            content="Evidence",
            token_count=1,
            content_sha256="content-hash",
            source_checksum_sha256="source-hash",
        ),
        embedding_model="test-model",
        embedding_dimensions=2,
        embedding=[0.1, 0.2],
    )


def test_supabase_store_syncs_and_prunes_stale_chunks() -> None:
    client = FakeSupabaseClient()
    client.selected = [{"chunk_id": "active"}, {"chunk_id": "stale"}]
    store = SupabaseVectorStore("url", "key", client=client)
    assert store.sync_source([embedded()]) == (1, 1)
    assert client.on_conflict == "chunk_id"
    assert client.deleted == ["stale"]
    assert client.upserted[0]["embedding"] == [0.1, 0.2]


def test_local_store_filters_and_ranks() -> None:
    safe = embedded("safe")
    crisis = EmbeddedChunk(
        chunk=ChunkRecord(
            chunk_id="crisis",
            source_id="crisis_source",
            chunk_index=0,
            title="Crisis",
            canonical_url="https://example.org/crisis",
            publisher="Publisher",
            topics=["suicide_and_self_harm_safety"],
            intended_use="crisis_reference",
            authority_tier="primary",
            language="en",
            content="Call a hotline",
            token_count=3,
            content_sha256="crisis-hash",
            source_checksum_sha256="source-hash",
        ),
        embedding_model="test-model",
        embedding_dimensions=2,
        embedding=[1.0, 0.0],
    )
    store = LocalVectorStore([crisis, safe])
    policy = policy_for(RetrievalMode.ordinary)
    hits = store.match(
        [0.1, 0.2],
        limit=5,
        similarity_threshold=0.0,
        policy=policy,
    )
    assert [hit.chunk_id for hit in hits] == ["safe"]


def test_cosine_similarity_identity() -> None:
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == 1.0


def test_supabase_match_receives_server_side_policy() -> None:
    client = FakeSupabaseClient()
    store = SupabaseVectorStore("url", "key", client=client)
    policy = policy_for(RetrievalMode.ordinary)
    results = store.match(
        [0.1, 0.2],
        limit=5,
        similarity_threshold=0.7,
        policy=policy,
    )
    assert len(results) == 1
    assert client.rpc_name == "match_companion_guide_chunks"
    assert "crisis_reference" not in client.rpc_params["p_allowed_intended_uses"]
    assert "suicide_and_self_harm_safety" in client.rpc_params["p_excluded_topics"]
