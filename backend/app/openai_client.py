from app.db.base import DataStore
from app.personality import SYSTEM_PROMPT


def build_context(store: DataStore, user_id: str) -> str:
    parts: list[str] = []

    memories = store.list_memories(user_id, limit=10)
    if memories:
        lines = "\n".join(f"- {memory.content}" for memory in memories)
        parts.append(f"关于用户的重要记忆：\n{lines}")

    latest_mood = store.latest_mood(user_id)
    if latest_mood:
        mood_line = f"用户最近的心情：{latest_mood.level}"
        if latest_mood.note:
            mood_line += f"（{latest_mood.note}）"
        parts.append(mood_line)

    return "\n\n".join(parts)


def generate_reply(history: list[dict[str, str]], user_message: str, context: str = "") -> str:
    from app.openai_client import get_client
    from app.config import settings

    system_content = SYSTEM_PROMPT
    if context:
        system_content = f"{SYSTEM_PROMPT}\n\n---\n\n{context}"

    client = get_client()
    messages = [{"role": "system", "content": system_content}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    response = client.chat.completions.create(
        model=settings.openai_model,
        messages=messages,
        temperature=0.8,
        max_tokens=400,
    )
    content = response.choices[0].message.content
    if not content:
        raise RuntimeError("OpenAI returned an empty response")
    return content.strip()
