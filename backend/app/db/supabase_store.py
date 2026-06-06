from datetime import UTC, datetime
from uuid import UUID

from supabase import Client, create_client

from app.db.base import DataStore
from app.models import Memory, Message, MessageRole, MoodLog


def _parse_ts(value: str) -> datetime:
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


class SupabaseStore(DataStore):
    def __init__(self, url: str, service_role_key: str) -> None:
        self._client: Client = create_client(url, service_role_key)

    def ensure_user(self, user_id: str) -> None:
        self._client.table("users").upsert({"id": user_id}).execute()

    def list_messages(self, user_id: str) -> list[Message]:
        result = (
            self._client.table("messages")
            .select("id, role, text, created_at")
            .eq("user_id", user_id)
            .order("created_at")
            .execute()
        )
        return [
            Message(
                id=UUID(row["id"]),
                role=MessageRole(row["role"]),
                text=row["text"],
                timestamp=_parse_ts(row["created_at"]),
            )
            for row in result.data or []
        ]

    def append_message(self, user_id: str, message: Message) -> Message:
        self.ensure_user(user_id)
        row = {
            "id": str(message.id),
            "user_id": user_id,
            "role": message.role.value,
            "text": message.text,
            "created_at": message.timestamp.isoformat(),
        }
        self._client.table("messages").insert(row).execute()
        return message

    def remove_last_message(self, user_id: str) -> None:
        result = (
            self._client.table("messages")
            .select("id")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if result.data:
            self._client.table("messages").delete().eq("id", result.data[0]["id"]).execute()

    def list_memories(self, user_id: str, limit: int = 50) -> list[Memory]:
        result = (
            self._client.table("memories")
            .select("id, content, created_at")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        rows = result.data or []
        rows.reverse()
        return [
            Memory(
                id=UUID(row["id"]),
                content=row["content"],
                timestamp=_parse_ts(row["created_at"]),
            )
            for row in rows
        ]

    def add_memory(self, user_id: str, content: str) -> Memory:
        self.ensure_user(user_id)
        memory = Memory(content=content)
        self._client.table("memories").insert(
            {
                "id": str(memory.id),
                "user_id": user_id,
                "content": memory.content,
                "created_at": memory.timestamp.isoformat(),
            }
        ).execute()
        return memory

    def add_mood_log(self, user_id: str, level: str, note: str = "") -> MoodLog:
        self.ensure_user(user_id)
        mood = MoodLog(level=level, note=note)
        self._client.table("mood_logs").insert(
            {
                "id": str(mood.id),
                "user_id": user_id,
                "level": mood.level,
                "note": mood.note,
                "created_at": mood.timestamp.isoformat(),
            }
        ).execute()
        return mood

    def list_mood_logs(self, user_id: str, limit: int = 20) -> list[MoodLog]:
        result = (
            self._client.table("mood_logs")
            .select("id, level, note, created_at")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return [
            MoodLog(
                id=UUID(row["id"]),
                level=row["level"],
                note=row.get("note") or "",
                timestamp=_parse_ts(row["created_at"]),
            )
            for row in result.data or []
        ]

    def latest_mood(self, user_id: str) -> MoodLog | None:
        result = (
            self._client.table("mood_logs")
            .select("id, level, note, created_at")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if not result.data:
            return None
        row = result.data[0]
        return MoodLog(
            id=UUID(row["id"]),
            level=row["level"],
            note=row.get("note") or "",
            timestamp=_parse_ts(row["created_at"]),
        )
