"""Persistence: in-memory for dev/tests; Supabase when env is configured."""

from datetime import datetime, timezone
from functools import lru_cache
from typing import Any
from uuid import UUID, uuid4

from app.config import get_settings
from app.models.schemas import MemoryResponse, MoodLogResponse

DEFAULT_MEMORIES: tuple[tuple[str, str], ...] = (
    ("preferred_name", "老婆"),
    ("tone", "stable boyfriend, warm, direct, lightly humorous"),
    ("avoid", "robotic analysis, generic therapy tone, excessive logic"),
    ("core_topics", "job search, coding, AI agents, emotional support, sleep"),
)


def row_to_memory(row: dict[str, Any]) -> MemoryResponse:
    return MemoryResponse(
        id=row["id"],
        user_id=row["user_id"],
        memory_key=row["memory_key"],
        memory_value=row["memory_value"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def row_to_mood(row: dict[str, Any]) -> MoodLogResponse:
    return MoodLogResponse(
        id=row["id"],
        user_id=row["user_id"],
        mood_score=row["mood_score"],
        anxiety_source=row["anxiety_source"],
        desired_support=row["desired_support"],
        note=row.get("note"),
        created_at=row["created_at"],
    )


def seed_default_memories(store: "InMemorySupabaseService", user_id: str) -> None:
    for key, value in DEFAULT_MEMORIES:
        store.upsert_memory(user_id, key, value)


class SupabaseService:
    def upsert_memory(
        self, user_id: str, memory_key: str, memory_value: str
    ) -> dict[str, Any]:
        raise NotImplementedError

    def list_memories(self, user_id: str) -> list[dict[str, Any]]:
        raise NotImplementedError

    def memories_as_map(self, user_id: str) -> dict[str, str]:
        raise NotImplementedError

    def create_mood_log(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    def get_latest_mood(self, user_id: str) -> dict[str, Any] | None:
        raise NotImplementedError

    def save_chat_turn(
        self,
        *,
        user_id: str,
        user_content: str,
        assistant_content: str,
        mode: str,
    ) -> dict[str, Any]:
        raise NotImplementedError

    def save_chat_turn_bubbles(
        self,
        *,
        user_id: str,
        user_content: str,
        bubbles: list[str],
        mode: str,
    ) -> dict[str, Any]:
        raise NotImplementedError

    def list_messages(self, user_id: str) -> list[dict[str, Any]]:
        raise NotImplementedError


class InMemorySupabaseService(SupabaseService):
    def __init__(self) -> None:
        self._memories: dict[tuple[str, str], dict[str, Any]] = {}
        self._mood_logs: dict[str, list[dict[str, Any]]] = {}
        self._messages: dict[str, list[dict[str, Any]]] = {}

    def upsert_memory(
        self, user_id: str, memory_key: str, memory_value: str
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        key = (user_id, memory_key)
        row = {
            "id": uuid4(),
            "user_id": UUID(user_id),
            "memory_key": memory_key,
            "memory_value": memory_value,
            "created_at": now,
            "updated_at": now,
        }
        if key in self._memories:
            row["id"] = self._memories[key]["id"]
            row["created_at"] = self._memories[key]["created_at"]
        self._memories[key] = row
        return row

    def list_memories(self, user_id: str) -> list[dict[str, Any]]:
        return [
            v for (uid, _), v in self._memories.items() if uid == user_id
        ]

    def memories_as_map(self, user_id: str) -> dict[str, str]:
        return {
            m["memory_key"]: m["memory_value"]
            for m in self.list_memories(user_id)
        }

    def create_mood_log(self, payload: dict[str, Any]) -> dict[str, Any]:
        row = {
            "id": uuid4(),
            "user_id": UUID(payload["user_id"]),
            "mood_score": payload["mood_score"],
            "anxiety_source": payload["anxiety_source"],
            "desired_support": payload["desired_support"],
            "note": payload.get("note"),
            "created_at": datetime.now(timezone.utc),
        }
        self._mood_logs.setdefault(payload["user_id"], []).append(row)
        return row

    def get_latest_mood(self, user_id: str) -> dict[str, Any] | None:
        logs = self._mood_logs.get(user_id, [])
        if not logs:
            return None
        return max(logs, key=lambda r: r["created_at"])

    def save_chat_turn(
        self,
        *,
        user_id: str,
        user_content: str,
        assistant_content: str,
        mode: str,
    ) -> dict[str, Any]:
        return self.save_chat_turn_bubbles(
            user_id=user_id,
            user_content=user_content,
            bubbles=[assistant_content],
            mode=mode,
        )

    def save_chat_turn_bubbles(
        self,
        *,
        user_id: str,
        user_content: str,
        bubbles: list[str],
        mode: str,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        user_row = {
            "id": uuid4(),
            "user_id": UUID(user_id),
            "role": "user",
            "content": user_content,
            "mode": None,
            "created_at": now,
        }
        self._messages.setdefault(user_id, []).append(user_row)
        last_row: dict[str, Any] = {}
        for bubble in bubbles:
            last_row = {
                "id": uuid4(),
                "user_id": UUID(user_id),
                "role": "assistant",
                "content": bubble,
                "mode": mode,
                "created_at": now,
            }
            self._messages[user_id].append(last_row)
        return last_row

    def list_messages(self, user_id: str) -> list[dict[str, Any]]:
        return list(self._messages.get(user_id, []))


class SupabasePersistence(SupabaseService):
    """Real Supabase client using schema from supabase/schema.sql."""

    def __init__(self, url: str, service_role_key: str) -> None:
        from supabase import create_client

        self._client = create_client(url, service_role_key)

    def _ensure_user(self, user_id: str) -> None:
        self._client.table("users").upsert({"id": user_id}).execute()

    def find_user(self, user_id: str) -> dict[str, Any] | None:
        result = (
            self._client.table("users")
            .select("id, display_name, timezone, created_at")
            .eq("id", user_id)
            .limit(1)
            .execute()
        )
        rows = result.data or []
        return rows[0] if rows else None

    def upsert_memory(
        self, user_id: str, memory_key: str, memory_value: str
    ) -> dict[str, Any]:
        self._ensure_user(user_id)
        now = datetime.now(timezone.utc).isoformat()
        existing = (
            self._client.table("memories")
            .select("id, created_at")
            .eq("user_id", user_id)
            .eq("memory_key", memory_key)
            .limit(1)
            .execute()
        )
        rows = existing.data or []
        if rows:
            row_id = rows[0]["id"]
            created_at = rows[0]["created_at"]
            self._client.table("memories").update(
                {"memory_value": memory_value, "updated_at": now}
            ).eq("id", row_id).execute()
            return {
                "id": UUID(row_id),
                "user_id": UUID(user_id),
                "memory_key": memory_key,
                "memory_value": memory_value,
                "created_at": _parse_ts(created_at),
                "updated_at": _parse_ts(now),
            }

        new_id = str(uuid4())
        self._client.table("memories").insert(
            {
                "id": new_id,
                "user_id": user_id,
                "memory_key": memory_key,
                "memory_value": memory_value,
                "created_at": now,
                "updated_at": now,
            }
        ).execute()
        ts = _parse_ts(now)
        return {
            "id": UUID(new_id),
            "user_id": UUID(user_id),
            "memory_key": memory_key,
            "memory_value": memory_value,
            "created_at": ts,
            "updated_at": ts,
        }

    def list_memories(self, user_id: str) -> list[dict[str, Any]]:
        result = (
            self._client.table("memories")
            .select("id, user_id, memory_key, memory_value, created_at, updated_at")
            .eq("user_id", user_id)
            .order("memory_key")
            .execute()
        )
        return [_memory_row(r) for r in result.data or []]

    def memories_as_map(self, user_id: str) -> dict[str, str]:
        return {m["memory_key"]: m["memory_value"] for m in self.list_memories(user_id)}

    def create_mood_log(self, payload: dict[str, Any]) -> dict[str, Any]:
        self._ensure_user(payload["user_id"])
        new_id = str(uuid4())
        now = datetime.now(timezone.utc).isoformat()
        row = {
            "id": new_id,
            "user_id": payload["user_id"],
            "mood_score": payload["mood_score"],
            "anxiety_source": payload["anxiety_source"],
            "desired_support": payload["desired_support"],
            "note": payload.get("note"),
            "created_at": now,
        }
        self._client.table("mood_logs").insert(row).execute()
        return {
            "id": UUID(new_id),
            "user_id": UUID(payload["user_id"]),
            "mood_score": payload["mood_score"],
            "anxiety_source": payload["anxiety_source"],
            "desired_support": payload["desired_support"],
            "note": payload.get("note"),
            "created_at": _parse_ts(now),
        }

    def get_latest_mood(self, user_id: str) -> dict[str, Any] | None:
        result = (
            self._client.table("mood_logs")
            .select(
                "id, user_id, mood_score, anxiety_source, desired_support, note, created_at"
            )
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if not result.data:
            return None
        return _mood_row(result.data[0])

    def save_chat_turn(
        self,
        *,
        user_id: str,
        user_content: str,
        assistant_content: str,
        mode: str,
    ) -> dict[str, Any]:
        return self.save_chat_turn_bubbles(
            user_id=user_id,
            user_content=user_content,
            bubbles=[assistant_content],
            mode=mode,
        )

    def save_chat_turn_bubbles(
        self,
        *,
        user_id: str,
        user_content: str,
        bubbles: list[str],
        mode: str,
    ) -> dict[str, Any]:
        self._ensure_user(user_id)
        now = datetime.now(timezone.utc).isoformat()
        user_msg_id = str(uuid4())
        self._client.table("messages").insert(
            {
                "id": user_msg_id,
                "user_id": user_id,
                "role": "user",
                "content": user_content,
                "created_at": now,
            }
        ).execute()
        last_id = ""
        for bubble in bubbles:
            last_id = str(uuid4())
            self._client.table("messages").insert(
                {
                    "id": last_id,
                    "user_id": user_id,
                    "role": "assistant",
                    "content": bubble,
                    "mode": mode,
                    "created_at": now,
                }
            ).execute()
        return {
            "id": UUID(last_id),
            "user_id": UUID(user_id),
            "role": "assistant",
            "content": bubbles[-1],
            "mode": mode,
            "created_at": _parse_ts(now),
        }

    def list_messages(self, user_id: str) -> list[dict[str, Any]]:
        result = (
            self._client.table("messages")
            .select("id, user_id, role, content, mode, created_at")
            .eq("user_id", user_id)
            .order("created_at")
            .execute()
        )
        return [
            {
                "id": UUID(r["id"]),
                "user_id": UUID(r["user_id"]),
                "role": r["role"],
                "content": r["content"],
                "mode": r.get("mode"),
                "created_at": _parse_ts(r["created_at"]),
            }
            for r in result.data or []
        ]


def _parse_ts(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def _memory_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": UUID(row["id"]),
        "user_id": UUID(row["user_id"]),
        "memory_key": row["memory_key"],
        "memory_value": row["memory_value"],
        "created_at": _parse_ts(row["created_at"]),
        "updated_at": _parse_ts(row["updated_at"]),
    }


def _mood_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": UUID(row["id"]),
        "user_id": UUID(row["user_id"]),
        "mood_score": row["mood_score"],
        "anxiety_source": row["anxiety_source"],
        "desired_support": row["desired_support"],
        "note": row.get("note"),
        "created_at": _parse_ts(row["created_at"]),
    }


@lru_cache
def _in_memory_singleton() -> InMemorySupabaseService:
    store = InMemorySupabaseService()
    seed_default_memories(store, get_settings().dev_user_id)
    return store


_store_singleton: SupabaseService | None = None


def _probe_supabase(url: str, key: str, dev_user_id: str) -> SupabaseService | None:
    """Return SupabasePersistence if DB is reachable; else None (fallback to in-memory)."""
    try:
        store = SupabasePersistence(url, key)
        store.list_memories(dev_user_id)
        return store
    except Exception:
        return None


def get_supabase_service() -> SupabaseService:
    global _store_singleton
    if _store_singleton is not None:
        return _store_singleton

    settings = get_settings()
    if settings.supabase_url and settings.supabase_service_role_key:
        probed = _probe_supabase(
            settings.supabase_url,
            settings.supabase_service_role_key,
            settings.dev_user_id,
        )
        if probed is not None:
            _store_singleton = probed
            return probed

    _store_singleton = _in_memory_singleton()
    return _store_singleton
