"""Persistence: in-memory for dev/tests; Supabase when env is configured."""

from datetime import UTC, datetime
from functools import lru_cache
from typing import Any
from uuid import UUID, uuid4

from app.config import get_settings
from app.models.schemas import MemoryResponse, MoodLogResponse

DEFAULT_MEMORIES: tuple[tuple[str, str], ...] = (
    ("preferred_name", "老婆"),
    ("profile.preferred_address", "老婆"),
    ("profile.preferred_names", "老婆,宝宝,宝贝,亲爱的"),
    ("agent.use_dynamic_name", "true"),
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
    def find_user_by_apple_sub(self, apple_sub: str) -> dict[str, Any] | None:
        raise NotImplementedError

    def create_user_with_apple(
        self, user_id: str, apple_sub: str, display_name: str | None = None
    ) -> dict[str, Any]:
        raise NotImplementedError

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

    # ------------------------------------------------------------------
    # Mood Journal — extended
    # ------------------------------------------------------------------

    def list_mood_logs(self, user_id: str, limit: int = 30) -> list[dict[str, Any]]:
        raise NotImplementedError

    def update_mood_log(
        self, log_id: str, user_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        raise NotImplementedError

    def delete_mood_log(self, log_id: str, user_id: str) -> bool:
        raise NotImplementedError

    # ------------------------------------------------------------------
    # Reflection Studio
    # ------------------------------------------------------------------

    def create_reflection_session(
        self, user_id: str, journey_type: str
    ) -> dict[str, Any]:
        raise NotImplementedError

    def get_reflection_session(self, session_id: str) -> dict[str, Any] | None:
        raise NotImplementedError

    def append_reflection_message(
        self, session_id: str, role: str, content: str
    ) -> None:
        raise NotImplementedError

    def update_reflection_session_status(
        self, session_id: str, status: str
    ) -> None:
        raise NotImplementedError

    def add_reflection_hypothesis(
        self,
        *,
        session_id: str,
        user_id: str,
        statement: str,
        evidence: list[str],
        counter_evidence: list[str],
        alternative_explanations: list[str],
        confidence: str,
    ) -> dict[str, Any]:
        raise NotImplementedError

    def update_hypothesis_response(
        self, hypothesis_id: str, user_response: str
    ) -> dict[str, Any] | None:
        raise NotImplementedError

    def list_confirmed_insights(self, user_id: str) -> list[dict[str, Any]]:
        raise NotImplementedError

    def delete_insight(self, hypothesis_id: str, user_id: str) -> bool:
        raise NotImplementedError

    # ------------------------------------------------------------------
    # Planwise
    # ------------------------------------------------------------------

    def create_planwise_direction(
        self, user_id: str, direction: str, user_defined_meaning: str | None
    ) -> dict[str, Any]:
        raise NotImplementedError

    def list_planwise_directions(self, user_id: str) -> list[dict[str, Any]]:
        raise NotImplementedError

    def update_planwise_direction(
        self, direction_id: str, user_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        raise NotImplementedError

    def delete_planwise_direction(self, direction_id: str, user_id: str) -> bool:
        raise NotImplementedError

    def create_planwise_experiment(
        self, direction_id: str, user_id: str, description: str, optional: bool
    ) -> dict[str, Any]:
        raise NotImplementedError

    def list_planwise_experiments(self, direction_id: str) -> list[dict[str, Any]]:
        raise NotImplementedError

    def update_planwise_experiment(
        self, experiment_id: str, user_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        raise NotImplementedError

    def delete_memory(self, memory_id: str, user_id: str) -> bool:
        raise NotImplementedError

    # ------------------------------------------------------------------
    # Feedback (RL)
    # ------------------------------------------------------------------

    def save_feedback(
        self,
        user_id: str,
        message_id: str,
        rating: int,
        message_content: str | None = None,
        correction: str | None = None,
        trigger: str = "thumbs",
    ) -> dict[str, Any]:
        raise NotImplementedError

    def get_recent_feedback(
        self, user_id: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        raise NotImplementedError


class InMemorySupabaseService(SupabaseService):
    def __init__(self) -> None:
        self._memories: dict[tuple[str, str], dict[str, Any]] = {}
        self._mood_logs: dict[str, list[dict[str, Any]]] = {}
        self._messages: dict[str, list[dict[str, Any]]] = {}
        self._scheduled: list[dict[str, Any]] = []
        self._user_ids: set[str] = set()
        self._reflection_sessions: list[dict[str, Any]] = []
        self._reflection_hypotheses: list[dict[str, Any]] = []
        self._planwise_directions: list[dict[str, Any]] = []
        self._planwise_experiments: list[dict[str, Any]] = []
        self._feedback: list[dict[str, Any]] = []
        self._users: list[dict[str, Any]] = []

    def find_user_by_apple_sub(self, apple_sub: str) -> dict[str, Any] | None:
        return next((u for u in self._users if u.get("apple_sub") == apple_sub), None)

    def create_user_with_apple(
        self, user_id: str, apple_sub: str, display_name: str | None = None
    ) -> dict[str, Any]:
        row = {
            "id": UUID(user_id),
            "apple_sub": apple_sub,
            "display_name": display_name,
            "created_at": datetime.now(UTC),
        }
        self._users.append(row)
        self._user_ids.add(user_id)
        return row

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
        all_ids: list[str] = []
        for bubble in bubbles:
            last_row = {
                "id": uuid4(),
                "user_id": UUID(user_id),
                "role": "assistant",
                "content": bubble,
                "mode": mode,
                "created_at": now,
            }
            all_ids.append(str(last_row["id"]))
            self._messages[user_id].append(last_row)
        last_row["bubble_ids"] = all_ids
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

    # ------------------------------------------------------------------
    # Mood Journal — extended (InMemory)
    # ------------------------------------------------------------------

    def list_mood_logs(self, user_id: str, limit: int = 30) -> list[dict[str, Any]]:
        logs = sorted(
            [m for m in self._mood_logs.get(user_id, [])],
            key=lambda m: m["created_at"],
            reverse=True,
        )
        return logs[:limit]

    def update_mood_log(
        self, log_id: str, user_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        for log in self._mood_logs.get(user_id, []):
            if str(log["id"]) == log_id:
                log.update(updates)
                return log
        return None

    def delete_mood_log(self, log_id: str, user_id: str) -> bool:
        logs = self._mood_logs.get(user_id, [])
        before = len(logs)
        self._mood_logs[user_id] = [m for m in logs if str(m["id"]) != log_id]
        return len(self._mood_logs[user_id]) < before

    # ------------------------------------------------------------------
    # Reflection Studio (InMemory)
    # ------------------------------------------------------------------

    def create_reflection_session(
        self, user_id: str, journey_type: str
    ) -> dict[str, Any]:
        self._user_ids.add(user_id)
        now = datetime.now(UTC)
        session: dict[str, Any] = {
            "id": str(uuid4()),
            "user_id": user_id,
            "journey_type": journey_type,
            "status": "active",
            "messages": [],
            "created_at": now,
            "updated_at": now,
        }
        self._reflection_sessions.append(session)
        return session

    def get_reflection_session(self, session_id: str) -> dict[str, Any] | None:
        for s in self._reflection_sessions:
            if s["id"] == session_id:
                s["hypotheses"] = [
                    h for h in self._reflection_hypotheses if h["session_id"] == session_id
                ]
                return s
        return None

    def append_reflection_message(
        self, session_id: str, role: str, content: str
    ) -> None:
        for s in self._reflection_sessions:
            if s["id"] == session_id:
                s["messages"].append(
                    {"role": role, "content": content, "created_at": datetime.now(UTC).isoformat()}
                )
                s["updated_at"] = datetime.now(UTC)
                return

    def update_reflection_session_status(self, session_id: str, status: str) -> None:
        for s in self._reflection_sessions:
            if s["id"] == session_id:
                s["status"] = status
                s["updated_at"] = datetime.now(UTC)
                return

    def add_reflection_hypothesis(
        self,
        *,
        session_id: str,
        user_id: str,
        statement: str,
        evidence: list[str],
        counter_evidence: list[str],
        alternative_explanations: list[str],
        confidence: str,
    ) -> dict[str, Any]:
        h: dict[str, Any] = {
            "id": str(uuid4()),
            "session_id": session_id,
            "user_id": user_id,
            "statement": statement,
            "evidence": evidence,
            "counter_evidence": counter_evidence,
            "alternative_explanations": alternative_explanations,
            "confidence": confidence,
            "user_response": "not_reviewed",
            "created_at": datetime.now(UTC),
        }
        self._reflection_hypotheses.append(h)
        return h

    def update_hypothesis_response(
        self, hypothesis_id: str, user_response: str
    ) -> dict[str, Any] | None:
        for h in self._reflection_hypotheses:
            if h["id"] == hypothesis_id:
                h["user_response"] = user_response
                return h
        return None

    def list_confirmed_insights(self, user_id: str) -> list[dict[str, Any]]:
        return [
            h for h in self._reflection_hypotheses
            if h["user_id"] == user_id
            and h["user_response"] in ("confirmed", "partly_confirmed")
        ]

    def delete_insight(self, hypothesis_id: str, user_id: str) -> bool:
        before = len(self._reflection_hypotheses)
        self._reflection_hypotheses = [
            h for h in self._reflection_hypotheses
            if not (h["id"] == hypothesis_id and h["user_id"] == user_id)
        ]
        return len(self._reflection_hypotheses) < before

    # ------------------------------------------------------------------
    # Planwise (InMemory)
    # ------------------------------------------------------------------

    def create_planwise_direction(
        self, user_id: str, direction: str, user_defined_meaning: str | None
    ) -> dict[str, Any]:
        self._user_ids.add(user_id)
        now = datetime.now(UTC)
        d: dict[str, Any] = {
            "id": str(uuid4()),
            "user_id": user_id,
            "direction": direction,
            "user_defined_meaning": user_defined_meaning,
            "status": "active",
            "created_at": now,
            "updated_at": now,
        }
        self._planwise_directions.append(d)
        return d

    def list_planwise_directions(self, user_id: str) -> list[dict[str, Any]]:
        return sorted(
            [d for d in self._planwise_directions if d["user_id"] == user_id],
            key=lambda d: d["created_at"],
            reverse=True,
        )

    def update_planwise_direction(
        self, direction_id: str, user_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        for d in self._planwise_directions:
            if d["id"] == direction_id and d["user_id"] == user_id:
                d.update(updates)
                d["updated_at"] = datetime.now(UTC)
                return d
        return None

    def delete_planwise_direction(self, direction_id: str, user_id: str) -> bool:
        before = len(self._planwise_directions)
        self._planwise_directions = [
            d for d in self._planwise_directions
            if not (d["id"] == direction_id and d["user_id"] == user_id)
        ]
        return len(self._planwise_directions) < before

    def create_planwise_experiment(
        self, direction_id: str, user_id: str, description: str, optional: bool
    ) -> dict[str, Any]:
        now = datetime.now(UTC)
        e: dict[str, Any] = {
            "id": str(uuid4()),
            "direction_id": direction_id,
            "user_id": user_id,
            "description": description,
            "optional": optional,
            "status": "not_started",
            "reflection": None,
            "created_at": now,
            "updated_at": now,
        }
        self._planwise_experiments.append(e)
        return e

    def list_planwise_experiments(self, direction_id: str) -> list[dict[str, Any]]:
        return [e for e in self._planwise_experiments if e["direction_id"] == direction_id]

    def update_planwise_experiment(
        self, experiment_id: str, user_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        for e in self._planwise_experiments:
            if e["id"] == experiment_id and e["user_id"] == user_id:
                e.update(updates)
                e["updated_at"] = datetime.now(UTC)
                return e
        return None

    def delete_memory(self, memory_id: str, user_id: str) -> bool:
        key = next(
            (k for k, v in self._memories.items()
             if str(v.get("id", "")) == memory_id and k[0] == user_id),
            None,
        )
        if key:
            del self._memories[key]
            return True
        return False

    def save_feedback(
        self,
        user_id: str,
        message_id: str,
        rating: int,
        message_content: str | None = None,
        correction: str | None = None,
        trigger: str = "thumbs",
    ) -> dict[str, Any]:
        row: dict[str, Any] = {
            "id": uuid4(),
            "user_id": user_id,
            "message_id": message_id,
            "message_content": message_content,
            "rating": rating,
            "correction": correction,
            "trigger": trigger,
            "created_at": datetime.now(UTC),
        }
        self._feedback.append(row)
        return row

    def get_recent_feedback(self, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
        user_fb = [f for f in self._feedback if f["user_id"] == user_id]
        return sorted(user_fb, key=lambda x: x["created_at"], reverse=True)[:limit]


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

    def find_user_by_apple_sub(self, apple_sub: str) -> dict[str, Any] | None:
        result = (
            self._client.table("users")
            .select("id, display_name, apple_sub, created_at")
            .eq("apple_sub", apple_sub)
            .limit(1)
            .execute()
        )
        rows = result.data or []
        return rows[0] if rows else None

    def create_user_with_apple(
        self, user_id: str, apple_sub: str, display_name: str | None = None
    ) -> dict[str, Any]:
        now = datetime.now(UTC).isoformat()
        row: dict[str, Any] = {
            "id": user_id,
            "apple_sub": apple_sub,
            "created_at": now,
        }
        if display_name:
            row["display_name"] = display_name
        self._client.table("users").insert(row).execute()
        return row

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
        all_ids: list[str] = []
        for bubble in bubbles:
            last_id = str(uuid4())
            all_ids.append(last_id)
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
            "bubble_ids": all_ids,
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

    # ------------------------------------------------------------------
    # Mood Journal — extended (Supabase)
    # ------------------------------------------------------------------

    def list_mood_logs(self, user_id: str, limit: int = 30) -> list[dict[str, Any]]:
        result = (
            self._client.table("mood_logs")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return result.data or []

    def update_mood_log(
        self, log_id: str, user_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        result = (
            self._client.table("mood_logs")
            .update(updates)
            .eq("id", log_id)
            .eq("user_id", user_id)
            .execute()
        )
        rows = result.data or []
        return rows[0] if rows else None

    def delete_mood_log(self, log_id: str, user_id: str) -> bool:
        result = (
            self._client.table("mood_logs")
            .delete()
            .eq("id", log_id)
            .eq("user_id", user_id)
            .execute()
        )
        return bool(result.data)

    # ------------------------------------------------------------------
    # Reflection Studio (Supabase)
    # ------------------------------------------------------------------

    def create_reflection_session(
        self, user_id: str, journey_type: str
    ) -> dict[str, Any]:
        import json as _json

        self._ensure_user(user_id)
        now = datetime.now(UTC).isoformat()
        row_id = str(uuid4())
        self._client.table("reflection_sessions").insert(
            {
                "id": row_id,
                "user_id": user_id,
                "journey_type": journey_type,
                "status": "active",
                "messages": _json.dumps([]),
                "created_at": now,
                "updated_at": now,
            }
        ).execute()
        return {
            "id": row_id,
            "user_id": user_id,
            "journey_type": journey_type,
            "status": "active",
            "messages": [],
            "created_at": _parse_ts(now),
            "updated_at": _parse_ts(now),
        }

    def get_reflection_session(self, session_id: str) -> dict[str, Any] | None:
        import json as _json

        result = (
            self._client.table("reflection_sessions")
            .select("*")
            .eq("id", session_id)
            .limit(1)
            .execute()
        )
        rows = result.data or []
        if not rows:
            return None
        row = rows[0]
        if isinstance(row.get("messages"), str):
            row["messages"] = _json.loads(row["messages"])
        hyp_result = (
            self._client.table("reflection_hypotheses")
            .select("*")
            .eq("session_id", session_id)
            .order("created_at")
            .execute()
        )
        row["hypotheses"] = hyp_result.data or []
        return row

    def append_reflection_message(
        self, session_id: str, role: str, content: str
    ) -> None:
        import json as _json

        session = self.get_reflection_session(session_id)
        if not session:
            return
        msgs = list(session.get("messages") or [])
        msgs.append({"role": role, "content": content, "created_at": datetime.now(UTC).isoformat()})
        now = datetime.now(UTC).isoformat()
        self._client.table("reflection_sessions").update(
            {"messages": _json.dumps(msgs), "updated_at": now}
        ).eq("id", session_id).execute()

    def update_reflection_session_status(self, session_id: str, status: str) -> None:
        self._client.table("reflection_sessions").update(
            {"status": status, "updated_at": datetime.now(UTC).isoformat()}
        ).eq("id", session_id).execute()

    def add_reflection_hypothesis(
        self,
        *,
        session_id: str,
        user_id: str,
        statement: str,
        evidence: list[str],
        counter_evidence: list[str],
        alternative_explanations: list[str],
        confidence: str,
    ) -> dict[str, Any]:
        import json as _json

        row_id = str(uuid4())
        now = datetime.now(UTC).isoformat()
        self._client.table("reflection_hypotheses").insert(
            {
                "id": row_id,
                "session_id": session_id,
                "user_id": user_id,
                "statement": statement,
                "evidence": _json.dumps(evidence),
                "counter_evidence": _json.dumps(counter_evidence),
                "alternative_explanations": _json.dumps(alternative_explanations),
                "confidence": confidence,
                "user_response": "not_reviewed",
                "created_at": now,
            }
        ).execute()
        return {
            "id": row_id,
            "session_id": session_id,
            "user_id": user_id,
            "statement": statement,
            "evidence": evidence,
            "counter_evidence": counter_evidence,
            "alternative_explanations": alternative_explanations,
            "confidence": confidence,
            "user_response": "not_reviewed",
        }

    def update_hypothesis_response(
        self, hypothesis_id: str, user_response: str
    ) -> dict[str, Any] | None:
        result = (
            self._client.table("reflection_hypotheses")
            .update({"user_response": user_response})
            .eq("id", hypothesis_id)
            .execute()
        )
        rows = result.data or []
        return rows[0] if rows else None

    def list_confirmed_insights(self, user_id: str) -> list[dict[str, Any]]:
        import json as _json

        result = (
            self._client.table("reflection_hypotheses")
            .select("*")
            .eq("user_id", user_id)
            .in_("user_response", ["confirmed", "partly_confirmed"])
            .order("created_at", desc=True)
            .execute()
        )
        rows = result.data or []
        for row in rows:
            for field in ("evidence", "counter_evidence", "alternative_explanations"):
                if isinstance(row.get(field), str):
                    row[field] = _json.loads(row[field])
        return rows

    def delete_insight(self, hypothesis_id: str, user_id: str) -> bool:
        result = (
            self._client.table("reflection_hypotheses")
            .delete()
            .eq("id", hypothesis_id)
            .eq("user_id", user_id)
            .execute()
        )
        return bool(result.data)

    # ------------------------------------------------------------------
    # Planwise (Supabase)
    # ------------------------------------------------------------------

    def create_planwise_direction(
        self, user_id: str, direction: str, user_defined_meaning: str | None
    ) -> dict[str, Any]:
        self._ensure_user(user_id)
        now = datetime.now(UTC).isoformat()
        row_id = str(uuid4())
        self._client.table("planwise_directions").insert(
            {
                "id": row_id,
                "user_id": user_id,
                "direction": direction,
                "user_defined_meaning": user_defined_meaning,
                "status": "active",
                "created_at": now,
                "updated_at": now,
            }
        ).execute()
        return {
            "id": row_id,
            "user_id": user_id,
            "direction": direction,
            "user_defined_meaning": user_defined_meaning,
            "status": "active",
            "created_at": _parse_ts(now),
        }

    def list_planwise_directions(self, user_id: str) -> list[dict[str, Any]]:
        result = (
            self._client.table("planwise_directions")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return result.data or []

    def update_planwise_direction(
        self, direction_id: str, user_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        updates["updated_at"] = datetime.now(UTC).isoformat()
        result = (
            self._client.table("planwise_directions")
            .update(updates)
            .eq("id", direction_id)
            .eq("user_id", user_id)
            .execute()
        )
        rows = result.data or []
        return rows[0] if rows else None

    def delete_planwise_direction(self, direction_id: str, user_id: str) -> bool:
        result = (
            self._client.table("planwise_directions")
            .delete()
            .eq("id", direction_id)
            .eq("user_id", user_id)
            .execute()
        )
        return bool(result.data)

    def create_planwise_experiment(
        self, direction_id: str, user_id: str, description: str, optional: bool
    ) -> dict[str, Any]:
        now = datetime.now(UTC).isoformat()
        row_id = str(uuid4())
        self._client.table("planwise_experiments").insert(
            {
                "id": row_id,
                "direction_id": direction_id,
                "user_id": user_id,
                "description": description,
                "optional": optional,
                "status": "not_started",
                "reflection": None,
                "created_at": now,
                "updated_at": now,
            }
        ).execute()
        return {
            "id": row_id,
            "direction_id": direction_id,
            "user_id": user_id,
            "description": description,
            "optional": optional,
            "status": "not_started",
            "reflection": None,
            "created_at": _parse_ts(now),
        }

    def list_planwise_experiments(self, direction_id: str) -> list[dict[str, Any]]:
        result = (
            self._client.table("planwise_experiments")
            .select("*")
            .eq("direction_id", direction_id)
            .order("created_at")
            .execute()
        )
        return result.data or []

    def update_planwise_experiment(
        self, experiment_id: str, user_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        updates["updated_at"] = datetime.now(UTC).isoformat()
        result = (
            self._client.table("planwise_experiments")
            .update(updates)
            .eq("id", experiment_id)
            .eq("user_id", user_id)
            .execute()
        )
        rows = result.data or []
        return rows[0] if rows else None

    def delete_memory(self, memory_id: str, user_id: str) -> bool:
        result = (
            self._client.table("memories")
            .delete()
            .eq("id", memory_id)
            .eq("user_id", user_id)
            .execute()
        )
        return bool(result.data)

    def save_feedback(
        self,
        user_id: str,
        message_id: str,
        rating: int,
        message_content: str | None = None,
        correction: str | None = None,
        trigger: str = "thumbs",
    ) -> dict[str, Any]:
        self._ensure_user(user_id)
        new_id = str(uuid4())
        now = datetime.now(UTC).isoformat()
        row: dict[str, Any] = {
            "id": new_id,
            "user_id": user_id,
            "message_id": message_id,
            "rating": rating,
            "trigger": trigger,
            "created_at": now,
        }
        if message_content is not None:
            row["message_content"] = message_content
        if correction is not None:
            row["correction"] = correction
        self._client.table("message_feedback").insert(row).execute()
        return {"id": new_id, "created_at": _parse_ts(now)}

    def get_recent_feedback(self, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
        try:
            result = (
                self._client.table("message_feedback")
                .select("id, rating, message_content, correction, trigger, created_at")
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .limit(limit)
                .execute()
            )
            return result.data or []
        except Exception:
            return []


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
