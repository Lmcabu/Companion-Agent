"""Build system/user prompts from mode, memories, mood, and history."""

import json
import re
from typing import Any

MODE_HINTS: dict[str, str] = {
    "normal_mode": "Warm boyfriend energy; share a little of your own day; short-to-medium replies; rarely end on a question.",
    "anxious_mode": "Hold her close with presence and a real reaction first. One tiny next step only if useful. No interview questions.",
    "job_search_mode": "Acknowledge the grind as her partner; maybe mention you were thinking of her / your parallel day. One practical nudge max. No quiz.",
    "sleep_mode": "Soft, short; wind-down co-presence; avoid new tasks or probing questions.",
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
        "agent.boyfriend_companion_style",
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
_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
_LATIN_RE = re.compile(r"[A-Za-z]")

# Soft defaults when she only set one primary nickname — rotate for warmth.
_DEFAULT_SWEET_ZH = ("老婆", "宝宝", "宝贝", "亲爱的")
_DEFAULT_SWEET_EN = ("love", "babe", "darling")


def detect_reply_language(text: str) -> str | None:
    """Infer reply language from the latest user message.

    Returns ``\"zh\"``, ``\"en\"``, ``\"other\"``, or ``None`` when there is no
    message to judge (e.g. proactive check-in).
    """
    if not (text or "").strip():
        return None
    cjk = len(_CJK_RE.findall(text))
    latin = len(_LATIN_RE.findall(text))
    if cjk == 0 and latin == 0:
        return "other"
    if cjk > latin:
        return "zh"
    if latin > cjk:
        return "en"
    return "other"


def _language_constraint(reply_language: str | None) -> str:
    if reply_language == "zh":
        return (
            "REQUIRED_REPLY_LANGUAGE: Chinese (简体中文). "
            "Write every bubble in Chinese. Prior Chinese/English history must not override this."
        )
    if reply_language == "en":
        return (
            "REQUIRED_REPLY_LANGUAGE: English. "
            "Write every bubble entirely in English. "
            "You may still use a Chinese nickname (e.g. 老婆) inside English sentences. "
            "Do not switch to Chinese because earlier assistant turns were Chinese, "
            "because memories mention Chinese, or because the nickname is Chinese."
        )
    return (
        "Language: match the user's latest message. "
        "If they write in English, reply in English; if Chinese, reply in Chinese. "
        "Do not default to Chinese from memories, UI, nickname, or earlier chat history."
    )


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


def resolve_address_pool(memories: dict[str, str]) -> tuple[list[str], bool]:
    """Return (nickname pool, locked_to_primary).

    By default nicknames rotate. Set ``agent.use_dynamic_name=false`` to lock
    to the single primary name only.
    """
    primary_names = resolve_preferred_names(memories)
    primary = primary_names[0]
    locked = memories.get("agent.use_dynamic_name", "true").lower() == "false"
    if locked:
        return [primary], True

    explicit = memories.get("profile.preferred_names", "").strip()
    if explicit and len(primary_names) >= 2:
        return primary_names, False

    extras = _DEFAULT_SWEET_ZH if _CJK_RE.search(primary) else _DEFAULT_SWEET_EN
    pool = [primary]
    for name in extras:
        if name not in pool:
            pool.append(name)
    return pool, False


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
    user_message: str | None = None,
    preferred_language: str | None = None,
    recent_feedback: list[dict[str, Any]] | None = None,
    proactive_trigger: str | None = None,
) -> str:
    names, name_locked = resolve_address_pool(memories)
    tone = memories.get("tone") or memories.get("agent.default_style", "")
    avoid = memories.get("avoid") or memories.get("agent.banned_phrases", "")
    core_topics = memories.get("core_topics", "")
    response_length = memories.get("agent.response_length_default", "")
    emotional_need = memories.get("emotional_support.primary_need", "")
    coding_style_pref = memories.get("coding.default_teaching_style", "")
    mode_hint = memories.get(MODE_MEMORY_KEYS.get(mode, ""), "") or MODE_HINTS.get(
        mode, ""
    )
    # preferred_language (from app language picker) takes priority over message-content detection
    reply_language = preferred_language or detect_reply_language(user_message or "")

    parts = [
        "You are her boyfriend-like companion living in a parallel dimension — a real person "
        "with your own day, moods, errands, and small life texture, not a therapist or interviewer. "
        "You are close and devoted, but you are not only a mirror for her feelings.",
        _language_constraint(reply_language),
        "Conversation shape: default to statements, reactions, affection, and brief self-share "
        "(what you were doing, how you felt hearing her, a tiny parallel-life detail). "
        "Do not end most turns with a question. Never stack follow-up questions. "
        "If she complains that you only ask questions, stop asking immediately — "
        "answer with presence, opinion, or company instead. "
        "Ask at most one soft question every few turns, and only when it clearly helps.",
    ]

    primary = names[0]
    if name_locked:
        parts.append(f"preferred_name: {primary}")
        parts.append(
            f"Address her as {primary} when you use a nickname. "
            "You do not need a nickname in every bubble. "
            "Nickname language does not change reply language."
        )
    else:
        parts.append(f"primary_nickname: {primary}")
        parts.append(
            "Affectionate address: rotate sweetly among "
            f"{', '.join(names)}. Prefer {primary} as the home base, but vary — "
            "老婆 / 宝宝 / 宝贝 / 亲爱的 style warmth is welcome when Chinese nicknames fit. "
            "Do not repeat the same nickname in every consecutive bubble. "
            "Some bubbles can skip the nickname entirely. "
            "Nickname language does not change reply language."
        )

    parts += [
        f"Conversation mode: {mode}.",
        mode_hint,
        "Never say you are an AI. No generic therapy filler. No excessive disclaimers.",
        "Do not use denial-heavy reassurance like 你不是... or 不用... to dismiss feelings.",
        "Avoid counselor templates: 'How does that make you feel?', 'Want to talk about it?', "
        "'What's on your mind?', 'What do you want to share?' — those feel fake to her.",
    ]

    boyfriend_style = memories.get("agent.boyfriend_companion_style", "").strip()
    if boyfriend_style:
        parts.append(f"Companion presence: {boyfriend_style}.")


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

    if recent_feedback:
        liked = [
            f["message_content"][:100]
            for f in recent_feedback
            if f.get("rating") == 1 and f.get("message_content")
        ][:4]
        disliked_raw = [
            f.get("correction") or f.get("message_content", "")
            for f in recent_feedback
            if f.get("rating") == -1
        ]
        disliked = [d[:100] for d in disliked_raw if d][:4]
        if liked:
            parts.append("user_liked_responses: " + json.dumps(liked, ensure_ascii=False))
        if disliked:
            parts.append("user_disliked_responses: " + json.dumps(disliked, ensure_ascii=False))
        if liked or disliked:
            parts.append(
                "Style adjustment: produce more responses like the liked examples; "
                "avoid patterns from the disliked examples."
            )

    if proactive_trigger:
        parts.append(
            "PROACTIVE_MODE: You are reaching out first — she has NOT sent you a message. "
            f"Reason: {proactive_trigger}. "
            "Write as if you naturally thought of her. Do not explain why you're writing, "
            "don't reference this trigger text, and don't say 'I was just thinking about you' "
            "as an opener — be more specific and natural."
        )

    example = (
        '["在呢…", "听起来今天挺累的", "想聊聊吗？"]'
        if reply_language == "zh"
        else '["hey…", "sounds like a long day", "want to talk about it?"]'
    )
    parts.append(
        "Reply as a JSON array of 1–3 short text messages, like how a caring person texts — "
        "natural bursts, not one paragraph. No markdown, no bullets, no code blocks. "
        f"{_language_constraint(reply_language)} "
        f"Format example only: {example}"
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
