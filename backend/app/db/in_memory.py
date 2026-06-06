from uuid import UUID

from app.db.base import DataStore
from app.models import Memory, Message, MoodLog


class InMemoryStore(DataStore):
    def __init__(self) -> None:
        self._messages: dict[str, list[Message]] = {}
        self._memories: dict[str, list[Memory]] = {}
        self._mood_logs: dict[str, list[MoodLog]] = {}

    def ensure_user(self, user_id: str) -> None:
        self._messages.setdefault(user_id, [])
        self._memories.setdefault(user_id, [])
        self._mood_logs.setdefault(user_id, [])

    def list_messages(self, user_id: str) -> list[Message]:
        return list(self._messages.get(user_id, []))

    def append_message(self, user_id: str, message: Message) -> Message:
        self.ensure_user(user_id)
        self._messages[user_id].append(message)
        return message

    def remove_last_message(self, user_id: str) -> None:
        rows = self._messages.get(user_id)
        if rows:
            rows.pop()

    def list_memories(self, user_id: str, limit: int = 50) -> list[Memory]:
        rows = self._memories.get(user_id, [])
        return list(reversed(rows[-limit:]))

    def add_memory(self, user_id: str, content: str) -> Memory:
        self.ensure_user(user_id)
        memory = Memory(content=content)
        self._memories[user_id].append(memory)
        return memory

    def add_mood_log(self, user_id: str, level: str, note: str = "") -> MoodLog:
        self.ensure_user(user_id)
        mood = MoodLog(level=level, note=note)
        self._mood_logs[user_id].append(mood)
        return mood

    def list_mood_logs(self, user_id: str, limit: int = 20) -> list[MoodLog]:
        rows = self._mood_logs.get(user_id, [])
        return list(reversed(rows[-limit:]))

    def latest_mood(self, user_id: str) -> MoodLog | None:
        rows = self._mood_logs.get(user_id, [])
        return rows[-1] if rows else None
