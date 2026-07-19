from types import SimpleNamespace

from app.services.guide_retrieval import (
    NullGuideRetriever,
    SafeGuideRetriever,
    SupabaseGuideRetriever,
    hit_is_allowed,
    policy_for,
)
from app.services.safety_mode import SafetyRetrievalMode


def test_ordinary_policy_excludes_crisis():
    policy = policy_for(SafetyRetrievalMode.ordinary)
    assert not hit_is_allowed(
        intended_use="crisis_reference",
        topics=["suicide_and_self_harm_safety"],
        policy=policy,
    )
    assert hit_is_allowed(
        intended_use="psychoeducation",
        topics=["emotional_validation"],
        policy=policy,
    )


def test_null_retriever_returns_empty():
    assert (
        NullGuideRetriever().retrieve("hello", mode=SafetyRetrievalMode.ordinary) == []
    )


def test_safe_retriever_swallows_errors():
    class Boom:
        def retrieve(self, query, *, mode, limit=3):
            raise RuntimeError("network down")

    assert (
        SafeGuideRetriever(Boom()).retrieve("hello", mode=SafetyRetrievalMode.ordinary)
        == []
    )


def test_supabase_retriever_filters_client_side():
    class FakeEmbeddings:
        def create(self, **kwargs):
            return SimpleNamespace(data=[SimpleNamespace(embedding=[0.1, 0.2])])

    class FakeRpc:
        def execute(self):
            return SimpleNamespace(
                data=[
                    {
                        "source_id": "bad",
                        "title": "Crisis",
                        "canonical_url": "https://example.org/c",
                        "intended_use": "crisis_reference",
                        "topics": ["suicide_and_self_harm_safety"],
                        "content": "Call for help",
                        "similarity": 0.9,
                    },
                    {
                        "source_id": "good",
                        "title": "Comfort",
                        "canonical_url": "https://example.org/g",
                        "intended_use": "psychoeducation",
                        "topics": ["emotional_validation"],
                        "content": "It is okay to feel sad.",
                        "similarity": 0.8,
                    },
                ]
            )

    class FakeClient:
        def rpc(self, name, params):
            assert name == "match_companion_guide_chunks"
            assert "crisis_reference" not in params["p_allowed_intended_uses"]
            return FakeRpc()

    retriever = SupabaseGuideRetriever(
        openai_api_key="test",
        supabase_url="https://example.supabase.co",
        supabase_service_role_key="key",
        client=FakeClient(),
        openai_client=SimpleNamespace(embeddings=FakeEmbeddings()),
    )
    hits = retriever.retrieve("I feel sad", mode=SafetyRetrievalMode.ordinary)
    assert [hit.source_id for hit in hits] == ["good"]
