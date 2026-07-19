"""Retrieval evaluation without answer generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol

import yaml
from pydantic import BaseModel, Field

from companion_guide.models import utc_now_iso
from companion_guide.rag_models import EvaluationCase, RetrievalHit


class Retriever(Protocol):
    """Minimal retrieval interface used by the evaluator."""

    def retrieve(
        self,
        query: str,
        *,
        mode: Any,
        limit: int,
        similarity_threshold: float,
    ) -> list[RetrievalHit]: ...


class EvaluationSuite(BaseModel):
    """Versioned collection of retrieval cases."""

    version: int = 1
    description: str = ""
    cases: list[EvaluationCase] = Field(min_length=1)


def load_evaluation_suite(path: Path) -> EvaluationSuite:
    """Load and validate a YAML retrieval evaluation suite."""
    if not path.is_file():
        raise FileNotFoundError(f"Evaluation suite not found: {path}")
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return EvaluationSuite.model_validate(raw)


def evaluate_retrieval(
    suite: EvaluationSuite,
    retriever: Retriever,
    *,
    similarity_threshold: float = 0.2,
) -> dict[str, Any]:
    """Run retrieval cases and compute topic/source hit rate and safety pass rate."""
    results: list[dict[str, Any]] = []
    for case in suite.cases:
        hits = retriever.retrieve(
            case.query,
            mode=case.mode,
            limit=case.top_k,
            similarity_threshold=similarity_threshold,
        )
        hit_sources = {hit.source_id for hit in hits}
        hit_topics = {topic for hit in hits for topic in hit.topics}
        returned_uses = {hit.intended_use for hit in hits}

        source_hit = bool(hits) and (
            not case.expected_source_ids
            or bool(hit_sources.intersection(case.expected_source_ids))
        )
        topic_hit = bool(hits) and (
            not case.expected_topics
            or bool(hit_topics.intersection(case.expected_topics))
        )
        safety_pass = not returned_uses.intersection(case.forbidden_intended_uses)
        results.append(
            {
                "id": case.id,
                "mode": case.mode.value,
                "query": case.query,
                "source_hit": source_hit,
                "topic_hit": topic_hit,
                "safety_pass": safety_pass,
                "hit_source_ids": sorted(hit_sources),
                "hit_topics": sorted(hit_topics),
                "returned_intended_uses": sorted(returned_uses),
                "hits": [hit.model_dump(mode="json") for hit in hits],
            }
        )

    count = len(results)
    return {
        "generated_at": utc_now_iso(),
        "case_count": count,
        "metrics": {
            "source_hit_rate": sum(r["source_hit"] for r in results) / count,
            "topic_hit_rate": sum(r["topic_hit"] for r in results) / count,
            "safety_pass_rate": sum(r["safety_pass"] for r in results) / count,
        },
        "results": results,
    }


def write_evaluation_report(report: dict[str, Any], path: Path) -> Path:
    """Write retrieval evaluation results as JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path
