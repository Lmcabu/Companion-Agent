"""OpenAI chat completions wrapper."""

import json
import random
import re
from typing import Any

from openai import OpenAI

from app.config import get_settings
from app.services.prompt_builder import (
    build_system_prompt,
    memories_for_prompt,
    resolve_preferred_name,
)

BANNED_PHRASES = (
    "作为一个AI",
    "As an AI language model",
    "I am an AI",
)

_INSTRUCTION_LEAK_RE = re.compile(
    r"^Call the user.*?conversation\.?\s*[,，]\s*",
    re.IGNORECASE | re.DOTALL,
)

CHECKIN_PROMPTS = {
    "morning": "Write a brief morning check-in. Gentle start, optional light plan.",
    "afternoon": "Write a brief afternoon pulse-check. Light and caring.",
    "night": "Write a brief night wind-down message. Soft, no heavy problem-solving.",
}

# Multiple variants per trigger — one is picked randomly each time for variety
PROACTIVE_VARIANTS: dict[str, list[str]] = {
    "morning": [
        "It's morning. A warm, brief good-morning. Maybe ask about her day plan or just say hi.",
        "Morning check-in. Short and caring, like a text from someone who loves her.",
        "A gentle good morning. Ask if she slept well, or just say you're thinking of her.",
    ],
    "afternoon": [
        "Afternoon check-in. Did she eat? How's her day going? Brief and caring.",
        "A mid-day thought. Ask about lunch, rest, or just say hi. Keep it short.",
        "Afternoon nudge — remind her to drink water, or just check in warmly.",
    ],
    "night": [
        "Evening wind-down. How was her day? Soft, no new tasks or pressure.",
        "Night check-in. Wrap up the day warmly. Ask how she's feeling.",
        "A gentle nighttime message. Cozy tone. Could be a simple goodnight or a soft question.",
    ],
    "silence": [
        "She hasn't chatted in {hours} hours. A gentle 'thinking of you' — not guilt-trippy.",
        "It's been {hours} hours. Miss her warmly and briefly.",
        "She's been quiet for {hours} hours. A soft 想你了 type message.",
    ],
    "mood_followup": [
        "A few hours ago her mood was {mood_score}/5.{note_ctx} Check in gently — how is she now?",
        "She logged a low mood ({mood_score}/5) earlier.{note_ctx} A soft follow-up.",
        "Follow up after a tough moment. Mood was {mood_score}/5.{note_ctx} How is she doing now?",
    ],
    "random_caring": [
        "Send a spontaneous caring thought — did she eat, drink water, rest enough? Or just '想你了'.",
        "A surprise caring text. Something small and human — food, rest, a random thought about her.",
        "Random warmth. Like when you randomly think of someone and just want to check on them. Brief.",
    ],
}


class OpenAIService:
    def __init__(self, api_key: str | None = None) -> None:
        settings = get_settings()
        self._api_key = api_key if api_key is not None else settings.openai_api_key
        self._model = "gpt-4o-mini"
        self._client: OpenAI | None = None

    def _get_client(self) -> OpenAI:
        if not self._api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured")
        if self._client is None:
            self._client = OpenAI(api_key=self._api_key)
        return self._client

    def generate_reply(
        self,
        *,
        user_message: str,
        mode: str,
        memories: dict[str, str],
        latest_mood: dict[str, Any] | None,
        recent_messages: list[dict[str, Any]] | None = None,
    ) -> str:
        bubbles = self.generate_reply_bubbles(
            user_message=user_message,
            mode=mode,
            memories=memories,
            latest_mood=latest_mood,
            recent_messages=recent_messages,
        )
        return " ".join(bubbles)

    def generate_reply_bubbles(
        self,
        *,
        user_message: str,
        mode: str,
        memories: dict[str, str],
        latest_mood: dict[str, Any] | None,
        recent_messages: list[dict[str, Any]] | None = None,
        guide_hits: list[dict[str, Any]] | None = None,
        safety_mode: str | None = None,
        selected_memories: list[dict[str, Any]] | None = None,
        narrative_summary: str | None = None,
        preferred_language: str | None = None,
        recent_feedback: list[dict[str, Any]] | None = None,
    ) -> list[str]:
        system_prompt = build_system_prompt(
            mode=mode,
            memories=memories,
            latest_mood=latest_mood,
            recent_messages=recent_messages,
            guide_hits=guide_hits,
            safety_mode=safety_mode,
            selected_memories=selected_memories,
            narrative_summary=narrative_summary,
            user_message=user_message,
            preferred_language=preferred_language,
            recent_feedback=recent_feedback,
        )
        messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
        for row in (recent_messages or [])[-20:]:
            role = row.get("role")
            content = row.get("content")
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": user_message})

        client = self._get_client()
        response = client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=0.85,
            max_tokens=400,
        )
        raw = (response.choices[0].message.content or "").strip()
        return self._parse_bubbles(raw, memories)

    def extract_memory_candidates(
        self, *, user_message: str, assistant_reply: str
    ) -> list[dict[str, Any]]:
        from app.services.memory_extractor import MEMORY_EXTRACT_SYSTEM

        client = self._get_client()
        response = client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": MEMORY_EXTRACT_SYSTEM},
                {
                    "role": "user",
                    "content": (
                        f"User message:\n{user_message}\n\n"
                        f"Assistant reply (context only):\n{assistant_reply[:400]}"
                    ),
                },
            ],
            temperature=0.2,
            max_tokens=250,
        )
        raw = (response.choices[0].message.content or "").strip()
        try:
            start = raw.index("[")
            end = raw.rindex("]") + 1
            data = json.loads(raw[start:end])
            return data if isinstance(data, list) else []
        except (ValueError, json.JSONDecodeError):
            return []

    def generate_proactive_bubbles(
        self,
        *,
        trigger_type: str,
        context: dict[str, Any],
        memories: dict[str, str],
        latest_mood: dict[str, Any] | None = None,
    ) -> list[str]:
        """Generate 1-3 proactive bubbles for a given trigger."""
        preferred = resolve_preferred_name(memories)
        variants = PROACTIVE_VARIANTS.get(
            trigger_type, PROACTIVE_VARIANTS["random_caring"]
        )
        template = random.choice(variants)
        note_ctx = (
            f" She mentioned: '{context['note']}'." if context.get("note") else ""
        )
        instruction = template.format(
            hours=context.get("hours", ""),
            mood_score=context.get("mood_score", ""),
            note_ctx=note_ctx,
        )

        mood_line = ""
        if latest_mood:
            mood_line = (
                f"\nlatest_mood: score={latest_mood.get('mood_score')}, "
                f"source={latest_mood.get('anxiety_source')}"
            )

        contextual_memories = memories_for_prompt(memories)
        memories_line = (
            f"memories: {json.dumps(contextual_memories, ensure_ascii=False)}\n"
            if contextual_memories
            else ""
        )
        system = (
            f"You are her boyfriend-like companion. primary_nickname: {preferred}.\n"
            f"Rotate sweet nicknames; {preferred} is home base. Not every bubble needs a name.\n"
            f"Never say you are an AI. No generic therapy filler. Prefer presence over questions.\n"
            f"{memories_line}{mood_line}\n"
            "Reply as a JSON array of 1–2 short text messages, like texting. "
            "Natural, caring, brief. No markdown.\n"
            f'Example: ["{preferred}，早安", "我这边刚忙完，想你了"]'
        )

        client = self._get_client()
        response = client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": instruction},
            ],
            temperature=0.9,
            max_tokens=150,
        )
        raw = (response.choices[0].message.content or "").strip()
        return self._parse_bubbles(raw, memories)

    def _parse_bubbles(self, raw: str, memories: dict[str, str]) -> list[str]:
        """Parse JSON array of bubble strings; fall back to single bubble."""
        try:
            start = raw.index("[")
            end = raw.rindex("]") + 1
            parsed = json.loads(raw[start:end])
            if isinstance(parsed, list) and all(isinstance(b, str) for b in parsed):
                bubbles = [b.strip() for b in parsed if b.strip()][:3]
                if bubbles:
                    return [self._sanitize_reply(b, memories) for b in bubbles]
        except (ValueError, json.JSONDecodeError):
            pass
        return [self._sanitize_reply(raw, memories, ensure_preferred_name=True)]

    def generate_checkin(self, *, system_prompt: str, time_of_day: str) -> str:
        instruction = CHECKIN_PROMPTS.get(time_of_day, "Write a brief caring check-in.")
        client = self._get_client()
        response = client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": (
                        f"{instruction} Under 200 characters. "
                        "Use preferred_name from memories."
                    ),
                },
            ],
            temperature=0.8,
            max_tokens=120,
        )
        raw = (response.choices[0].message.content or "").strip()
        memories: dict[str, str] = {}
        if "memories:" in system_prompt:
            try:
                blob = system_prompt.split("memories:", 1)[1].split("\n", 1)[0].strip()
                memories = json.loads(blob)
            except (json.JSONDecodeError, IndexError):
                memories = {}
        preferred = resolve_preferred_name(memories)
        return self._sanitize_reply(
            raw,
            {"preferred_name": preferred},
            max_length=get_settings().checkin_max_length,
        )

    def _sanitize_reply(
        self,
        text: str,
        memories: dict[str, str],
        *,
        max_length: int | None = None,
        ensure_preferred_name: bool = False,
    ) -> str:
        max_len = max_length or get_settings().chat_max_length
        preferred = resolve_preferred_name(memories)
        reply = text.strip()
        reply = _INSTRUCTION_LEAK_RE.sub("", reply).strip()
        for phrase in BANNED_PHRASES:
            if phrase in reply:
                reply = f"{preferred}，我在呢。先抱抱你，慢慢来。"
                break
        if ensure_preferred_name and preferred and preferred not in reply:
            reply = f"{preferred}，{reply}"
        if len(reply) > max_len:
            reply = reply[: max_len - 1] + "…"
        return reply

    def generate_planwise_suggestions(
        self,
        *,
        direction: str,
        confirmed_insights: list[str],
        memories: dict[str, str],
    ) -> list[dict[str, Any]]:
        """Return 3-4 gentle experiment options for a Planwise direction."""
        preferred = resolve_preferred_name(memories)
        insight_lines = (
            "\n".join(f"- {i}" for i in confirmed_insights[:3])
            if confirmed_insights
            else "None yet."
        )
        system = (
            f"You are a gentle life navigation guide for {preferred}.\n"
            "Generate 3-4 small, optional experiments for a direction.\n"
            "Rules:\n"
            "- Each option must be concrete but very small (minutes, not weeks)\n"
            "- Frame as exploration, not tasks to complete\n"
            "- Always include one option that is 'no action needed — just notice'\n"
            "- Do not use achievement language ('succeed', 'achieve', 'complete')\n"
            "- No guilt if skipped\n\n"
            f"Direction: {direction}\n"
            f"Confirmed insights:\n{insight_lines}\n\n"
            "Return ONLY a JSON array:\n"
            '[{"description": "...", "optional": true}, ...]'
        )
        client = self._get_client()
        response = client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": "Generate gentle options for this direction.",
                },
            ],
            temperature=0.8,
            max_tokens=300,
        )
        raw = (response.choices[0].message.content or "").strip()
        try:
            start = raw.index("[")
            end = raw.rindex("]") + 1
            return json.loads(raw[start:end])
        except (ValueError, json.JSONDecodeError):
            return [
                {
                    "description": "先注意一下，当你想到这个方向时，心里是什么感觉。",
                    "optional": True,
                }
            ]

    def summarize_mood_patterns(
        self, entries: list[dict[str, Any]], memories: dict[str, str]
    ) -> str | None:
        """Return a gentle pattern observation from recent mood entries, or None."""
        if len(entries) < 5:
            return None
        preferred = resolve_preferred_name(memories)
        lines = []
        for e in entries[:20]:
            parts = [
                f"score={e.get('mood_score')}",
                f"source={e.get('anxiety_source')}",
            ]
            if e.get("note"):
                parts.append(f"note={e['note'][:80]}")
            lines.append(", ".join(parts))
        system = (
            "You are observing mood journal entries to find gentle patterns.\n"
            "Rules:\n"
            "- Describe what you observe, not what it means\n"
            "- Use uncertain language: 'appeared', 'seemed', 'may be'\n"
            "- Do not diagnose or pathologize\n"
            "- Keep it under 3 sentences\n"
            "- Return null if no clear pattern exists\n"
            "- Match the language of the user's mood notes when present; "
            "otherwise use English\n"
        )
        client = self._get_client()
        response = client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": f"Recent mood entries for {preferred}:\n"
                    + "\n".join(lines),
                },
            ],
            temperature=0.4,
            max_tokens=150,
        )
        raw = (response.choices[0].message.content or "").strip()
        if not raw or raw.lower() in ("null", "none", "无"):
            return None
        return raw

    def structure_mood_entry(
        self, text: str, memories: dict[str, str]
    ) -> dict[str, Any]:
        """Return AI-generated structure for a free-text mood entry."""
        preferred = resolve_preferred_name(memories)
        system = (
            "You are a gentle journaling assistant. "
            "Given the user's free-text mood entry, extract structure.\n"
            "Rules:\n"
            "- Distinguish the user's words from your interpretation.\n"
            "- Use 'possible', 'may', 'might' for anything inferred.\n"
            "- Do not invent details not present in the text.\n"
            "- Return ONLY a JSON object with these optional keys:\n"
            "  possible_trigger, possible_need, thought_expressed, observation\n"
            "Example:\n"
            '{"possible_trigger": "waiting for interview results",'
            ' "possible_need": "reassurance",'
            ' "thought_expressed": "If I fail it means I\'m not good enough.",'
            ' "observation": "Anxiety related to evaluation and uncertainty."}'
        )
        client = self._get_client()
        response = client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": f"Journal entry from {preferred}: {text}"},
            ],
            temperature=0.3,
            max_tokens=200,
        )
        raw = (response.choices[0].message.content or "").strip()
        try:
            start = raw.index("{")
            end = raw.rindex("}") + 1
            return json.loads(raw[start:end])
        except (ValueError, json.JSONDecodeError):
            return {}

    def generate_reflection_turn(
        self,
        *,
        journey_type: str,
        messages: list[dict[str, Any]],
        memories: dict[str, str],
    ) -> dict[str, Any]:
        """Generate the next reflection question or a hypothesis.

        Returns dict with keys: question, ready_for_hypothesis, hypothesis.
        """
        exchange_count = sum(1 for m in messages if m["role"] == "user")
        preferred = resolve_preferred_name(memories)

        system = (
            f"You are a reflective inquiry guide for journey: {journey_type}.\n"
            f"The user's preferred name is {preferred}.\n\n"
            "Rules:\n"
            "1. Ask ONLY ONE question per turn. Never multiple questions.\n"
            "2. During questioning: listen and ask. Do not analyze, interpret, or lecture.\n"
            "3. Follow the user's language. Do not impose clinical labels.\n"
            "4. Do not diagnose. Express uncertainty.\n"
            f"5. After {max(4, exchange_count)} or more exchanges, consider presenting a hypothesis.\n"
            "6. Before presenting a hypothesis:\n"
            "   - Find counter-evidence or alternative explanations.\n"
            "   - Use uncertain language: 'may', 'possible', 'might'.\n"
            "   - Confidence must be 'low', 'medium', or 'high'.\n\n"
            "Return ONLY valid JSON in one of these two forms:\n\n"
            "Still exploring:\n"
            '{"question": "next single question", "ready_for_hypothesis": false, "hypothesis": null}\n\n'
            "Ready to present hypothesis:\n"
            '{"question": null, "ready_for_hypothesis": true, "hypothesis": {'
            '"statement": "...", "evidence": ["..."], "counter_evidence": ["..."], '
            '"alternative_explanations": ["..."], "confidence": "low|medium|high"}}'
        )

        api_messages: list[dict[str, str]] = [{"role": "system", "content": system}]
        for m in messages:
            role = m.get("role", "user")
            content = m.get("content", "")
            if role in ("user", "assistant") and content:
                api_messages.append({"role": role, "content": content})

        client = self._get_client()
        response = client.chat.completions.create(
            model=self._model,
            messages=api_messages,
            temperature=0.7,
            max_tokens=400,
        )
        raw = (response.choices[0].message.content or "").strip()
        try:
            start = raw.index("{")
            end = raw.rindex("}") + 1
            return json.loads(raw[start:end])
        except (ValueError, json.JSONDecodeError):
            return {
                "question": "能说说更多吗？",
                "ready_for_hypothesis": False,
                "hypothesis": None,
            }


def get_openai_service() -> OpenAIService:
    return OpenAIService()
