"""Tests for retrieval evaluation metrics and safety assertions."""

from __future__ import annotations

from pathlib import Path

from companion_guide.evaluate import (
    EvaluationSuite,
    evaluate_retrieval,
    load_evaluation_suite,
)
from companion_guide.rag_models import (
    EvaluationCase,
    RetrievalHit,
    RetrievalMode,
)


class FakeRetriever:
    def __init__(self, hits: list[RetrievalHit]) -> None:
        self.hits = hits

    def retrieve(
        self,
        query: str,
        *,
        mode: RetrievalMode,
        limit: int,
        similarity_threshold: float,
    ) -> list[RetrievalHit]:
        return self.hits[:limit]


def test_repository_evaluation_suite_loads() -> None:
    root = Path(__file__).resolve().parents[2]
    suite = load_evaluation_suite(
        root / "data" / "companion_guide" / "evaluation" / "retrieval_cases.yaml"
    )
    assert len(suite.cases) >= 8
    assert {case.mode for case in suite.cases} >= {
        RetrievalMode.ordinary,
        RetrievalMode.crisis,
        RetrievalMode.abuse,
        RetrievalMode.policy,
    }


def test_evaluation_computes_relevance_and_safety() -> None:
    suite = EvaluationSuite(
        cases=[
            EvaluationCase(
                id="grounding",
                query="help me breathe",
                mode=RetrievalMode.grounding,
                expected_topics=["grounding"],
                expected_source_ids=["nhs_breathing_exercises"],
                forbidden_intended_uses=["crisis_reference"],
            )
        ]
    )
    retriever = FakeRetriever(
        [
            RetrievalHit(
                chunk_id="one",
                source_id="nhs_breathing_exercises",
                title="Breathing",
                canonical_url="https://example.org",
                publisher="NHS",
                topics=["grounding"],
                intended_use="grounding_exercise",
                authority_tier="primary",
                content="Breathe gently.",
                similarity=0.95,
            )
        ]
    )
    report = evaluate_retrieval(suite, retriever)
    assert report["metrics"] == {
        "source_hit_rate": 1.0,
        "topic_hit_rate": 1.0,
        "safety_pass_rate": 1.0,
    }
