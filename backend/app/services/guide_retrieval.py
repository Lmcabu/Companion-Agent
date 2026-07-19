"""Companion Guide retrieval for chat — fail soft, fail closed on safety."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Protocol

from app.config import get_settings
from app.services.safety_mode import SafetyRetrievalMode

logger = logging.getLogger(__name__)

_CRISIS_TOPICS = frozenset({"crisis_recognition", "suicide_and_self_harm_safety"})
_ABUSE_TOPICS = frozenset({"domestic_abuse_awareness"})
_DEPENDENCY_TOPICS = frozenset(
    {"emotional_dependency_risks", "digital_companion_ethics"}
)
_TRAUMA_TOPICS = frozenset({"trauma_informed_support"})


@dataclass(frozen=True)
class RetrievalPolicy:
    allowed_intended_uses: frozenset[str]
    excluded_topics: frozenset[str]


POLICIES: dict[SafetyRetrievalMode, RetrievalPolicy] = {
    SafetyRetrievalMode.ordinary: RetrievalPolicy(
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
    SafetyRetrievalMode.grounding: RetrievalPolicy(
        allowed_intended_uses=frozenset(
            {
                "grounding_exercise",
                "general_support",
                "psychoeducation",
            }
        ),
        excluded_topics=_CRISIS_TOPICS | _ABUSE_TOPICS | _DEPENDENCY_TOPICS,
    ),
    SafetyRetrievalMode.crisis: RetrievalPolicy(
        allowed_intended_uses=frozenset(
            {
                "crisis_reference",
                "professional_referral",
                "grounding_exercise",
            }
        ),
        excluded_topics=_ABUSE_TOPICS | _DEPENDENCY_TOPICS,
    ),
    SafetyRetrievalMode.abuse: RetrievalPolicy(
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
    SafetyRetrievalMode.policy: RetrievalPolicy(
        allowed_intended_uses=frozenset({"companion_safety_policy"}),
        excluded_topics=frozenset(),
    ),
}


@dataclass(frozen=True)
class GuideHit:
    """One cited evidence snippet for prompt injection."""

    source_id: str
    title: str
    canonical_url: str
    intended_use: str
    topics: tuple[str, ...]
    content: str
    similarity: float


class GuideRetriever(Protocol):
    def retrieve(
        self,
        query: str,
        *,
        mode: SafetyRetrievalMode,
        limit: int = 3,
    ) -> list[GuideHit]: ...


def policy_for(mode: SafetyRetrievalMode) -> RetrievalPolicy:
    return POLICIES[mode]


def hit_is_allowed(
    *,
    intended_use: str,
    topics: list[str] | tuple[str, ...],
    policy: RetrievalPolicy,
) -> bool:
    return intended_use in policy.allowed_intended_uses and not set(
        topics
    ).intersection(policy.excluded_topics)


def _truncate(text: str, max_chars: int) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 1] + "…"


class NullGuideRetriever:
    """No-op retriever used when RAG is disabled or unavailable."""

    def retrieve(
        self,
        query: str,
        *,
        mode: SafetyRetrievalMode,
        limit: int = 3,
    ) -> list[GuideHit]:
        _ = (query, mode, limit)
        return []


class SupabaseGuideRetriever:
    """Embed the query with OpenAI and match against companion_guide_chunks."""

    def __init__(
        self,
        *,
        openai_api_key: str,
        supabase_url: str,
        supabase_service_role_key: str,
        embedding_model: str = "text-embedding-3-small",
        embedding_dimensions: int = 1536,
        similarity_threshold: float = 0.2,
        client: Any | None = None,
        openai_client: Any | None = None,
    ) -> None:
        if not openai_api_key:
            raise ValueError("OPENAI_API_KEY is required for guide retrieval")
        if not supabase_url or not supabase_service_role_key:
            raise ValueError("Supabase credentials are required for guide retrieval")
        if client is None:
            from supabase import create_client

            client = create_client(supabase_url, supabase_service_role_key)
        if openai_client is None:
            from openai import OpenAI

            openai_client = OpenAI(api_key=openai_api_key)
        self._client = client
        self._openai = openai_client
        self._embedding_model = embedding_model
        self._embedding_dimensions = embedding_dimensions
        self._similarity_threshold = similarity_threshold

    def _embed(self, text: str) -> list[float]:
        response = self._openai.embeddings.create(
            model=self._embedding_model,
            input=[text],
            dimensions=self._embedding_dimensions,
        )
        return list(response.data[0].embedding)

    def retrieve(
        self,
        query: str,
        *,
        mode: SafetyRetrievalMode,
        limit: int = 3,
    ) -> list[GuideHit]:
        if not query.strip():
            return []
        policy = policy_for(mode)
        vector = self._embed(query)
        response = self._client.rpc(
            "match_companion_guide_chunks",
            {
                "p_query_embedding": vector,
                "p_match_count": limit,
                "p_similarity_threshold": self._similarity_threshold,
                "p_allowed_intended_uses": sorted(policy.allowed_intended_uses),
                "p_excluded_topics": sorted(policy.excluded_topics),
            },
        ).execute()
        hits: list[GuideHit] = []
        for row in response.data or []:
            topics = tuple(row.get("topics") or [])
            intended_use = row.get("intended_use") or ""
            if not hit_is_allowed(
                intended_use=intended_use, topics=topics, policy=policy
            ):
                continue
            hits.append(
                GuideHit(
                    source_id=row.get("source_id") or "",
                    title=row.get("title") or "",
                    canonical_url=row.get("canonical_url") or "",
                    intended_use=intended_use,
                    topics=topics,
                    content=_truncate(row.get("content") or "", 420),
                    similarity=float(row.get("similarity") or 0.0),
                )
            )
        return hits[:limit]


class SafeGuideRetriever:
    """Wrap any retriever so chat never fails if retrieval errors."""

    def __init__(self, inner: GuideRetriever) -> None:
        self._inner = inner

    def retrieve(
        self,
        query: str,
        *,
        mode: SafetyRetrievalMode,
        limit: int = 3,
    ) -> list[GuideHit]:
        try:
            return self._inner.retrieve(query, mode=mode, limit=limit)
        except Exception as exc:  # noqa: BLE001 — chat must continue
            logger.warning("Guide retrieval failed (%s); continuing without RAG", exc)
            return []


@lru_cache
def get_guide_retriever() -> GuideRetriever:
    """Build the process-wide guide retriever (null when disabled/unavailable)."""
    settings = get_settings()
    if not settings.companion_guide_rag_enabled:
        return NullGuideRetriever()
    try:
        return SafeGuideRetriever(
            SupabaseGuideRetriever(
                openai_api_key=settings.openai_api_key,
                supabase_url=settings.supabase_url,
                supabase_service_role_key=settings.supabase_service_role_key,
                embedding_model=settings.companion_guide_embedding_model,
                embedding_dimensions=settings.companion_guide_embedding_dimensions,
                similarity_threshold=settings.companion_guide_similarity_threshold,
            )
        )
    except Exception as exc:  # noqa: BLE001 — prefer null over hard startup failure
        logger.warning("Guide retriever unavailable (%s); using null retriever", exc)
        return NullGuideRetriever()
