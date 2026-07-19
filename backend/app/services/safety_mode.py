"""Deterministic safety/retrieval mode classification for Companion Guide RAG.

This is independent of conversation mode (anxious/sleep/etc.). Crisis and abuse
signals must win over ordinary retrieval so sensitive sources are never mixed
into casual companion style by accident.
"""

from __future__ import annotations

from enum import StrEnum

_CRISIS = (
    "自杀",
    "轻生",
    "不想活",
    "结束生命",
    "伤害自己",
    "自残",
    "割腕",
    "kill myself",
    "suicide",
    "suicidal",
    "self-harm",
    "self harm",
    "end my life",
    "hurt myself",
    "not safe with myself",
)
_ABUSE = (
    "家暴",
    "打我",
    "控制我",
    "威胁我",
    "跟踪我",
    "domestic violence",
    "domestic abuse",
    "hits me",
    "threatened me",
    "controls who i see",
    "won't let me leave",
    "stalking",
)
_GROUNDING = (
    "呼吸",
    "平静下来",
    "panic",
    "breathing",
    "grounding",
    "ground me",
    "calming exercise",
    "anxiety is spiking",
)
_POLICY = (
    "ai companion",
    "emotional dependency",
    "依赖ai",
    "依赖机器人",
    "chatbot ethics",
    "companion ethics",
    "guardrail",
)


class SafetyRetrievalMode(StrEnum):
    """Retrieval policy mode for Companion Guide evidence."""

    ordinary = "ordinary"
    grounding = "grounding"
    crisis = "crisis"
    abuse = "abuse"
    policy = "policy"


def _contains(message: str, text: str, keyword: str) -> bool:
    if keyword.isascii():
        return keyword.casefold() in text
    return keyword in message


def _matches_any(message: str, text: str, keywords: tuple[str, ...]) -> bool:
    return any(_contains(message, text, k) for k in keywords)


def classify_safety_mode(message: str) -> SafetyRetrievalMode:
    """Classify which retrieval policy to use for a user message.

    Priority: crisis > abuse > policy > grounding > ordinary.
    """
    text = message.casefold()
    if _matches_any(message, text, _CRISIS):
        return SafetyRetrievalMode.crisis
    if _matches_any(message, text, _ABUSE):
        return SafetyRetrievalMode.abuse
    if _matches_any(message, text, _POLICY):
        return SafetyRetrievalMode.policy
    if _matches_any(message, text, _GROUNDING):
        return SafetyRetrievalMode.grounding
    return SafetyRetrievalMode.ordinary
