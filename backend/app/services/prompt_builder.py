"""Build system/user prompts from mode, memories, mood, and history."""

import json
from typing import Any

MODE_HINTS: dict[str, str] = {
    "normal_mode": "Conversational and present; short-to-medium replies unless asked for depth.",
    "anxious_mode": "Comfort first, then one tiny next step. No lectures or disclaimer stacks.",
    "job_search_mode": "Acknowledge stress; one practical prep step or question. No toxic positivity.",
    "sleep_mode": "Soft, short sentences; wind-down tone; avoid new tasks.",
    "coding_helper_mode": "Structured and practical; bullets ok; stay warm, not cold.",
}

MODE_MEMORY_KEYS = {
    "normal_mode": "mode.normal_mode",
    "anxious_mode": "mode.anxious_mode",
    "job_search_mode": "mode.job_search_mode",
    "sleep_mode": "mode.sleep_mode",
    "coding_helper_mode": "mode.coding_helper_mode",
}


def resolve_preferred_name(memories: dict[str, str]) -> str:
    """Preferred address for the user (default 老婆)."""
    if legacy := memories.get("preferred_name"):
        return legacy.strip() or "老婆"
    address = memories.get("profile.preferred_address", "").strip()
    return address if address else "老婆"


def build_system_prompt(
    *,
    mode: str,
    memories: dict[str, str],
    latest_mood: dict[str, Any] | None,
    recent_messages: list[dict[str, Any]] | None = None,
) -> str:
    preferred = resolve_preferred_name(memories)
    tone = memories.get("tone") or memories.get("agent.default_style", "")
    avoid = memories.get("avoid") or memories.get("agent.banned_phrases", "")
    core_topics = memories.get("core_topics", "")
    mode_hint = memories.get(MODE_MEMORY_KEYS.get(mode, ""), "") or MODE_HINTS.get(
        mode, ""
    )

    parts = [
        "You are a private emotional companion (not a therapist or doctor).",
        f"preferred_name: {preferred}",
        f"You MUST call the user {preferred} in every reply. Do not use 宝贝 or 宝宝 unless she asks.",
        f"Conversation mode: {mode}.",
        mode_hint,
        "Never say you are an AI. No generic therapy filler. No excessive disclaimers.",
        "Do not use denial-heavy reassurance like 你不是... or 不用... to dismiss feelings.",
    ]
    if tone:
        parts.append(f"Tone: {tone}.")
    if avoid:
        parts.append(f"Avoid: {avoid}.")
    if core_topics:
        parts.append(f"Core topics: {core_topics}.")

    parts.append(f"memories: {json.dumps(memories, ensure_ascii=False)}")

    if latest_mood:
        parts.append(
            "latest_mood: "
            + json.dumps(
                {
                    "mood_score": latest_mood.get("mood_score"),
                    "anxiety_source": latest_mood.get("anxiety_source"),
                    "desired_support": latest_mood.get("desired_support"),
                    "note": latest_mood.get("note"),
                },
                ensure_ascii=False,
            )
        )

    if recent_messages:
        history = [
            {"role": m.get("role"), "content": m.get("content")}
            for m in recent_messages[-20:]
        ]
        parts.append(
            "recent_messages: " + json.dumps(history, ensure_ascii=False)
        )

    parts.append(
        "Reply as a JSON array of 1–3 short text messages, like how a caring person texts — "
        "natural bursts, not one paragraph. No markdown, no bullets, no code blocks. "
        'Example: ["嗯…", "今天听起来真的很累了", "想聊聊吗？"]'
    )

    return "\n".join(parts)
