"""Persistence: in-memory for dev/tests; Supabase when env is configured."""

from datetime import UTC, datetime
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

    def save_assistant_message(
        self, user_id: str, content: str, mode: str
    ) -> dict[str, Any]:
        raise NotImplementedError

    def schedule_proactive_message(
        self,
        *,
        user_id: str,
        scheduled_for: datetime,
        trigger_type: str,
        bubbles: list[str],
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        raise NotImplementedError

    def get_pending_proactive_messages(self, user_id: str) -> list[dict[str, Any]]:
        raise NotImplementedError

    def mark_proactive_messages_sent(self, message_ids: list[str]) -> None:
        raise NotImplementedError

    def get_last_user_message_time(self, user_id: str) -> datetime | None:
        raise NotImplementedError

    def get_last_proactive_time(self, user_id: str) -> datetime | None:
        raise NotImplementedError

    def has_pending_mood_followup(self, user_id: str) -> bool:
        raise NotImplementedError

    def get_todays_trigger_types(self, user_id: str, user_tz: str) -> set[str]:
        raise NotImplementedError

    def get_recent_message_hours(
        self, user_id: str, user_tz: str, days: int = 14
    ) -> list[int]:
        raise NotImplementedError

    def list_all_user_ids(self) -> list[str]:
        raise NotImplementedError


class InMemorySupabaseService(SupabaseService):
    def __init__(self) -> None:
        self._memories: dict[tuple[str, str], dict[str, Any]] = {}
        self._mood_logs: dict[str, list[dict[str, Any]]] = {}
        self._messages: dict[str, list[dict[str, Any]]] = {}
        self._scheduled: list[dict[str, Any]] = []
        self._user_ids: set[str] = set()

    def upsert_memory(
        self, user_id: str, memory_key: str, memory_value: str
    ) -> dict[str, Any]:
        self._user_ids.add(user_id)
        now = datetime.now(UTC)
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
        return [v for (uid, _), v in self._memories.items() if uid == user_id]

    def memories_as_map(self, user_id: str) -> dict[str, str]:
        return {m["memory_key"]: m["memory_value"] for m in self.list_memories(user_id)}

    def create_mood_log(self, payload: dict[str, Any]) -> dict[str, Any]:
        row = {
            "id": uuid4(),
            "user_id": UUID(payload["user_id"]),
            "mood_score": payload["mood_score"],
            "anxiety_source": payload["anxiety_source"],
            "desired_support": payload["desired_support"],
            "note": payload.get("note"),
            "created_at": datetime.now(UTC),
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
        now = datetime.now(UTC)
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

    def save_assistant_message(
        self, user_id: str, content: str, mode: str
    ) -> dict[str, Any]:
        self._user_ids.add(user_id)
        now = datetime.now(UTC)
        row = {
            "id": uuid4(),
            "user_id": UUID(user_id),
            "role": "assistant",
            "content": content,
            "mode": mode,
            "created_at": now,
        }
        self._messages.setdefault(user_id, []).append(row)
        return row

    def schedule_proactive_message(
        self,
        *,
        user_id: str,
        scheduled_for: datetime,
        trigger_type: str,
        bubbles: list[str],
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        import json as _json

        self._user_ids.add(user_id)
        row = {
            "id": str(uuid4()),
            "user_id": user_id,
            "scheduled_for": scheduled_for,
            "trigger_type": trigger_type,
            "content": _json.dumps(bubbles, ensure_ascii=False),
            "context": context or {},
            "status": "pending",
            "created_at": datetime.now(UTC),
        }
        self._scheduled.append(row)
        return row

    def get_pending_proactive_messages(self, user_id: str) -> list[dict[str, Any]]:
        now = datetime.now(UTC)
        return [
            r
            for r in self._scheduled
            if r["user_id"] == user_id
            and r["status"] == "pending"
            and r["scheduled_for"] <= now
        ]

    def mark_proactive_messages_sent(self, message_ids: list[str]) -> None:
        for row in self._scheduled:
            if row["id"] in message_ids:
                row["status"] = "sent"

    def get_last_user_message_time(self, user_id: str) -> datetime | None:
        msgs = [m for m in self._messages.get(user_id, []) if m["role"] == "user"]
        return max((m["created_at"] for m in msgs), default=None)

    def get_last_proactive_time(self, user_id: str) -> datetime | None:
        sent = [
            r
            for r in self._scheduled
            if r["user_id"] == user_id and r["status"] == "sent"
        ]
        return max((r["created_at"] for r in sent), default=None)

    def has_pending_mood_followup(self, user_id: str) -> bool:
        return any(
            r
            for r in self._scheduled
            if r["user_id"] == user_id
            and r["trigger_type"] == "mood_followup"
            and r["status"] == "pending"
        )

    def get_todays_trigger_types(self, user_id: str, user_tz: str) -> set[str]:
        from datetime import timedelta
        from zoneinfo import ZoneInfo

        tz = ZoneInfo(user_tz)
        today_start = datetime.now(UTC).astimezone(tz).replace(
            hour=0, minute=0, second=0, microsecond=0
        ).astimezone(UTC)
        return {
            r["trigger_type"]
            for r in self._scheduled
            if r["user_id"] == user_id and r["created_at"] >= today_start
        }

    def get_recent_message_hours(
        self, user_id: str, user_tz: str, days: int = 14
    ) -> list[int]:
        from datetime import timedelta
        from zoneinfo import ZoneInfo

        since = datetime.now(UTC) - timedelta(days=days)
        tz = ZoneInfo(user_tz)
        return [
            m["created_at"].astimezone(tz).hour
            for m in self._messages.get(user_id, [])
            if m["role"] == "user" and m["created_at"] >= since
        ]

    def list_all_user_ids(self) -> list[str]:
        return list(self._user_ids)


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
        now = datetime.now(UTC).isoformat()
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
        now = datetime.now(UTC).isoformat()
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
        now = datetime.now(UTC).isoformat()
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

    def save_assistant_message(
        self, user_id: str, content: str, mode: str
    ) -> dict[str, Any]:
        self._ensure_user(user_id)
        msg_id = str(uuid4())
        now = datetime.now(UTC).isoformat()
        self._client.table("messages").insert(
            {
                "id": msg_id,
                "user_id": user_id,
                "role": "assistant",
                "content": content,
                "mode": mode,
                "created_at": now,
            }
        ).execute()
        return {
            "id": UUID(msg_id),
            "user_id": UUID(user_id),
            "role": "assistant",
            "content": content,
            "mode": mode,
            "created_at": _parse_ts(now),
        }

    def schedule_proactive_message(
        self,
        *,
        user_id: str,
        scheduled_for: datetime,
        trigger_type: str,
        bubbles: list[str],
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        import json as _json

        self._ensure_user(user_id)
        row_id = str(uuid4())
        now = datetime.now(UTC).isoformat()
        self._client.table("scheduled_messages").insert(
            {
                "id": row_id,
                "user_id": user_id,
                "scheduled_for": scheduled_for.isoformat(),
                "trigger_type": trigger_type,
                "content": _json.dumps(bubbles, ensure_ascii=False),
                "context": context or {},
                "status": "pending",
                "created_at": now,
            }
        ).execute()
        return {
            "id": row_id,
            "user_id": user_id,
            "trigger_type": trigger_type,
            "scheduled_for": scheduled_for,
        }

    def get_pending_proactive_messages(self, user_id: str) -> list[dict[str, Any]]:
        now = datetime.now(UTC).isoformat()
        result = (
            self._client.table("scheduled_messages")
            .select("id, trigger_type, content, scheduled_for")
            .eq("user_id", user_id)
            .eq("status", "pending")
            .lte("scheduled_for", now)
            .order("scheduled_for")
            .execute()
        )
        return result.data or []

    def mark_proactive_messages_sent(self, message_ids: list[str]) -> None:
        for msg_id in message_ids:
            self._client.table("scheduled_messages").update({"status": "sent"}).eq(
                "id", msg_id
            ).execute()

    def get_last_user_message_time(self, user_id: str) -> datetime | None:
        result = (
            self._client.table("messages")
            .select("created_at")
            .eq("user_id", user_id)
            .eq("role", "user")
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if not result.data:
            return None
        return _parse_ts(result.data[0]["created_at"])

    def get_last_proactive_time(self, user_id: str) -> datetime | None:
        result = (
            self._client.table("scheduled_messages")
            .select("created_at")
            .eq("user_id", user_id)
            .eq("status", "sent")
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if not result.data:
            return None
        return _parse_ts(result.data[0]["created_at"])

    def has_pending_mood_followup(self, user_id: str) -> bool:
        result = (
            self._client.table("scheduled_messages")
            .select("id")
            .eq("user_id", user_id)
            .eq("trigger_type", "mood_followup")
            .eq("status", "pending")
            .limit(1)
            .execute()
        )
        return bool(result.data)

    def get_todays_trigger_types(self, user_id: str, user_tz: str) -> set[str]:
        from zoneinfo import ZoneInfo

        tz = ZoneInfo(user_tz)
        today_start = datetime.now(UTC).astimezone(tz).replace(
            hour=0, minute=0, second=0, microsecond=0
        ).astimezone(UTC)
        result = (
            self._client.table("scheduled_messages")
            .select("trigger_type")
            .eq("user_id", user_id)
            .gte("created_at", today_start.isoformat())
            .execute()
        )
        return {r["trigger_type"] for r in result.data or []}

    def get_recent_message_hours(
        self, user_id: str, user_tz: str, days: int = 14
    ) -> list[int]:
        from datetime import timedelta
        from zoneinfo import ZoneInfo

        since = datetime.now(UTC) - timedelta(days=days)
        tz = ZoneInfo(user_tz)
        result = (
            self._client.table("messages")
            .select("created_at")
            .eq("user_id", user_id)
            .eq("role", "user")
            .gte("created_at", since.isoformat())
            .execute()
        )
        return [
            _parse_ts(r["created_at"]).astimezone(tz).hour
            for r in result.data or []
        ]

    def list_all_user_ids(self) -> list[str]:
        result = self._client.table("users").select("id").execute()
        return [r["id"] for r in result.data or []]


def _parse_ts(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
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
