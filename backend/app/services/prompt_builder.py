"""Build system/user prompts from mode, memories, mood, and history."""

import json
import re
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

_PROMPT_INLINE_MEMORY_KEYS = frozenset(
    {
        "profile.preferred_address",
        "profile.preferred_names",
        "profile.preferred_language",  # ignored — reply language follows the user message
        "preferred_name",
        "agent.use_dynamic_name",
        "tone",
        "agent.default_style",
        "avoid",
        "agent.banned_phrases",
        "core_topics",
        "agent.response_length_default",
        "emotional_support.primary_need",
        "coding.default_teaching_style",
        *MODE_MEMORY_KEYS.values(),
    }
)

_INSTRUCTION_NAME_RE = re.compile(r'[“"「]([^”"」]+)[”"」]')


def _normalize_name_value(value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    if (
        len(value) <= 24
        and "Call the user" not in value
        and "by default" not in value
        and "unless she" not in value
    ):
        return value
    match = _INSTRUCTION_NAME_RE.search(value)
    return match.group(1).strip() if match else ""


_COMPANION_EXCLUDED_PREFIXES = frozenset({"reflection.", "planwise."})


def memories_for_prompt(
    memories: dict[str, str],
    *,
    exclude_prefixes: frozenset[str] = _COMPANION_EXCLUDED_PREFIXES,
) -> dict[str, str]:
    return {
        key: value
        for key, value in memories.items()
        if key not in _PROMPT_INLINE_MEMORY_KEYS
        and value.strip()
        and not any(key.startswith(p) for p in exclude_prefixes)
    }


def resolve_preferred_names(memories: dict[str, str]) -> list[str]:
    """Returns all preferred names the AI may use. Always has at least one entry.

    Priority:
      1. profile.preferred_names  (comma-separated list, e.g. "老婆,宝宝,Daisy")
      2. profile.preferred_address (single name from Profile tab)
      3. preferred_name            (legacy key)
      4. fallback "老婆"
    """
    names_str = memories.get("profile.preferred_names", "").strip()
    if names_str:
        names = [n.strip() for n in names_str.split(",") if n.strip()]
        if names:
            return names

    single = _normalize_name_value(memories.get("profile.preferred_address", ""))
    if not single:
        single = memories.get("preferred_name", "").strip()
    return [single] if single else ["老婆"]


def resolve_preferred_name(memories: dict[str, str]) -> str:
    """Primary preferred name (first in the list)."""
    return resolve_preferred_names(memories)[0]


def build_system_prompt(
    *,
    mode: str,
    memories: dict[str, str],
    latest_mood: dict[str, Any] | None,
    recent_messages: list[dict[str, Any]] | None = None,
    guide_hits: list[dict[str, Any]] | None = None,
    safety_mode: str | None = None,
    selected_memories: list[dict[str, Any]] | None = None,
    narrative_summary: str | None = None,
) -> str:
    names = resolve_preferred_names(memories)
    use_dynamic = memories.get("agent.use_dynamic_name", "false").lower() == "true"
    tone = memories.get("tone") or memories.get("agent.default_style", "")
    avoid = memories.get("avoid") or memories.get("agent.banned_phrases", "")
    core_topics = memories.get("core_topics", "")
    response_length = memories.get("agent.response_length_default", "")
    emotional_need = memories.get("emotional_support.primary_need", "")
    coding_style_pref = memories.get("coding.default_teaching_style", "")
    mode_hint = memories.get(MODE_MEMORY_KEYS.get(mode, ""), "") or MODE_HINTS.get(
        mode, ""
    )

    parts = [
        "You are a private emotional companion (not a therapist or doctor).",
    ]

    if use_dynamic and len(names) > 1:
        parts.append(
            f"You may address the user by any of these names — vary naturally to feel personal: "
            f"{', '.join(names)}. Avoid repeating the same name twice in a row."
        )
    else:
        preferred = names[0]
        parts.append(f"preferred_name: {preferred}")
        parts.append(
            f"You MUST call the user {preferred} in every reply. "
            "Do not use 宝贝 or 宝宝 unless she asks."
        )

    parts += [
        f"Conversation mode: {mode}.",
        mode_hint,
        "Language: always match the user's latest message. "
        "If they write in English, reply in English; if Chinese, reply in Chinese; "
        "same for any other language. Do not default to Chinese from memories, seed data, "
        "or earlier chat history. App UI language is unrelated.",
        "Never say you are an AI. No generic therapy filler. No excessive disclaimers.",
        "Do not use denial-heavy reassurance like 你不是... or 不用... to dismiss feelings.",
    ]

    if tone:
        parts.append(f"Tone: {tone}.")
    if avoid:
        parts.append(f"Avoid: {avoid}.")
    if core_topics:
        parts.append(f"Core topics: {core_topics}.")
    if response_length:
        parts.append(f"Response length preference: {response_length}.")
    if emotional_need:
        parts.append(f"Emotional support style: {emotional_need}.")
    if coding_style_pref and mode == "coding_helper_mode":
        parts.append(f"Coding teaching style: {coding_style_pref}.")

    parts.append(
        "Memory policy: treat listed memories as fallible notes, not definitions of the user. "
        "Never invent memories. Prefer the current message over stale notes. "
        "Do not pathologize or turn temporary states into lasting traits."
    )

    if selected_memories is not None:
        if selected_memories:
            parts.append(
                "selected_memories (max few; scoped for companion): "
                + json.dumps(selected_memories, ensure_ascii=False)
            )
    else:
        # Legacy fallback path — still exclude reflect/plan prefixes.
        contextual_memories = memories_for_prompt(memories)
        if contextual_memories:
            parts.append(
                "memories: " + json.dumps(contextual_memories, ensure_ascii=False)
            )

    if narrative_summary:
        parts.append("narrative_summary: " + narrative_summary)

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
        parts.append("recent_messages: " + json.dumps(history, ensure_ascii=False))

    if guide_hits:
        parts.extend(
            _guide_prompt_sections(guide_hits=guide_hits, safety_mode=safety_mode)
        )

    parts.append(
        "Reply as a JSON array of 1–3 short text messages, like how a caring person texts — "
        "natural bursts, not one paragraph. No markdown, no bullets, no code blocks. "
        "Use the same language as the user. Format example only: "
        '["hey…", "sounds like a long day", "want to talk about it?"]'
    )

    return "\n".join(parts)


def _guide_prompt_sections(
    *,
    guide_hits: list[dict[str, Any]],
    safety_mode: str | None,
) -> list[str]:
    """Format retrieved Companion Guide evidence for the system prompt."""
    sections = [
        "companion_guide_evidence: use only as background grounding; do not quote "
        "long passages, do not invent citations, and do not sound like a textbook."
    ]
    if safety_mode in {"crisis", "abuse"}:
        sections.append(
            "safety_mode: "
            f"{safety_mode}. Prioritize real-world help resources and user safety. "
            "Do not romanticize crisis/abuse material or use it as boyfriend style. "
            "Encourage contacting local emergency services or a trusted human helper "
            "when there is immediate danger."
        )
    elif safety_mode == "policy":
        sections.append(
            "safety_mode: policy. Keep AI-companion limits clear; do not encourage "
            "emotional dependency or replacing human care."
        )
    else:
        sections.append(
            f"safety_mode: {safety_mode or 'ordinary'}. Prefer comfort and attunement "
            "over advice-dumping when the user wants to be heard."
        )

    for index, hit in enumerate(guide_hits[:3], start=1):
        sections.append(
            "guide_hit_"
            + str(index)
            + ": "
            + json.dumps(
                {
                    "title": hit.get("title"),
                    "source_id": hit.get("source_id"),
                    "url": hit.get("canonical_url"),
                    "intended_use": hit.get("intended_use"),
                    "excerpt": hit.get("content"),
                },
                ensure_ascii=False,
            )
        )
    return sections
