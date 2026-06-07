"""OpenAI chat completions wrapper."""

import json
from typing import Any

from openai import OpenAI

from app.config import get_settings
from app.services.prompt_builder import build_system_prompt, resolve_preferred_name

BANNED_PHRASES = (
    "作为一个AI",
    "As an AI language model",
    "I am an AI",
)

CHECKIN_PROMPTS = {
    "morning": "Write a brief morning check-in. Gentle start, optional light plan.",
    "afternoon": "Write a brief afternoon pulse-check. Light and caring.",
    "night": "Write a brief night wind-down message. Soft, no heavy problem-solving.",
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
    ) -> list[str]:
        system_prompt = build_system_prompt(
            mode=mode,
            memories=memories,
            latest_mood=latest_mood,
            recent_messages=recent_messages,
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

    def generate_checkin(
        self, *, system_prompt: str, time_of_day: str
    ) -> str:
        instruction = CHECKIN_PROMPTS.get(
            time_of_day, "Write a brief caring check-in."
        )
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
        for phrase in BANNED_PHRASES:
            if phrase in reply:
                reply = f"{preferred}，我在呢。先抱抱你，慢慢来。"
                break
        if ensure_preferred_name and preferred and preferred not in reply:
            reply = f"{preferred}，{reply}"
        if len(reply) > max_len:
            reply = reply[: max_len - 1] + "…"
        return reply


def get_openai_service() -> OpenAIService:
    return OpenAIService()
