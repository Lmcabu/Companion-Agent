"""Proactive messaging: behavior-driven check-ins, silence detection, mood follow-up."""

import logging
import random
from datetime import UTC, datetime, timedelta

log = logging.getLogger(__name__)

_scheduler = None

# ---------------------------------------------------------------------------
# Time helpers
# ---------------------------------------------------------------------------

def _parse_wake_sleep(memories: dict, active_hours: list[int]) -> tuple[int, int]:
    def _parse(s: str) -> int | None:
        try:
            return int(s.split(":")[0])
        except Exception:
            return None

    wake_h = _parse(memories.get("daily.wake_time", ""))
    sleep_h = _parse(memories.get("daily.sleep_time", ""))

    if active_hours:
        sorted_h = sorted(active_hours)
        if wake_h is None:
            wake_h = sorted_h[max(0, len(sorted_h) // 10)]
        if sleep_h is None:
            sleep_h = sorted_h[min(len(sorted_h) - 1, int(len(sorted_h) * 0.95))]

    return (wake_h or 8), (sleep_h or 23)


def _current_window(local_hour: int, wake_h: int, sleep_h: int) -> str | None:
    morning_start, morning_end = wake_h, wake_h + 2
    afternoon_start = max(12, wake_h + 3)
    afternoon_end = afternoon_start + 2
    night_start, night_end = sleep_h - 3, sleep_h - 1

    if morning_start <= local_hour < morning_end:
        return "morning"
    if afternoon_start <= local_hour < afternoon_end:
        return "afternoon"
    if night_start <= local_hour < night_end:
        return "night"
    return None


def _is_active_hour(local_hour: int, wake_h: int, sleep_h: int) -> bool:
    return wake_h <= local_hour < sleep_h


def _minutes_since(dt: datetime | None) -> float | None:
    if dt is None:
        return None
    return (datetime.now(UTC) - dt).total_seconds() / 60


def _parse_msg_time(msg: dict) -> datetime:
    t = msg.get("created_at")
    if isinstance(t, datetime):
        return t if t.tzinfo else t.replace(tzinfo=UTC)
    if isinstance(t, str):
        try:
            d = datetime.fromisoformat(t.replace("Z", "+00:00"))
            return d if d.tzinfo else d.replace(tzinfo=UTC)
        except (ValueError, AttributeError):
            pass
    return datetime.min.replace(tzinfo=UTC)


def _was_in_conversation_recently(messages: list[dict], window_minutes: int = 120) -> bool:
    """True if there was a back-and-forth within the last window_minutes."""
    cutoff = datetime.now(UTC) - timedelta(minutes=window_minutes)
    recent = [m for m in messages if _parse_msg_time(m) > cutoff]
    return (
        any(m.get("role") == "user" for m in recent)
        and any(m.get("role") == "assistant" for m in recent)
    )


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------

def _generate_and_schedule(
    user_id: str, trigger_type: str, context: dict | None = None
) -> None:
    import asyncio

    from app.config import get_settings
    from app.services.agent_service import run_proactive_agent
    from app.services.supabase_service import get_supabase_service

    store = get_supabase_service()
    settings = get_settings()
    context = context or {}

    try:
        bubbles = asyncio.run(
            run_proactive_agent(
                user_id=user_id,
                trigger_type=trigger_type,
                context=context,
                store=store,
                openai_api_key=settings.openai_api_key,
                model=settings.agent_model,
                tavily_api_key=settings.tavily_api_key,
            )
        )
    except Exception:
        log.exception(
            "proactive generation failed user=%s trigger=%s", user_id, trigger_type
        )
        return

    store.schedule_proactive_message(
        user_id=user_id,
        scheduled_for=datetime.now(UTC),
        trigger_type=trigger_type,
        bubbles=bubbles,
        context=context,
    )
    log.info(
        "proactive message scheduled user=%s trigger=%s bubbles=%d",
        user_id, trigger_type, len(bubbles),
    )


# ---------------------------------------------------------------------------
# Scheduler jobs
# ---------------------------------------------------------------------------

def _check_daily_windows() -> None:
    """
    Runs hourly. Fires morning/afternoon/night check-ins — but ONLY between
    conversations (last user message > 20 min ago). Also fires random_caring
    at 30% chance during the afternoon window.
    """
    from zoneinfo import ZoneInfo
    from app.services.supabase_service import get_supabase_service

    try:
        store = get_supabase_service()
        now_utc = datetime.now(UTC)

        for user_id in store.list_all_user_ids():
            # Skip if user is in an active session (last message < 20 min ago)
            minutes_since_last = _minutes_since(store.get_last_user_message_time(user_id))
            if minutes_since_last is not None and minutes_since_last < 20:
                continue

            user = store.find_user(user_id)
            tz_str = (user or {}).get("timezone") or "America/New_York"
            try:
                tz = ZoneInfo(tz_str)
            except Exception:
                tz = ZoneInfo("America/New_York")

            local_hour = now_utc.astimezone(tz).hour
            memories = store.memories_as_map(user_id)
            active_hours = store.get_recent_message_hours(user_id, tz_str)
            wake_h, sleep_h = _parse_wake_sleep(memories, active_hours)

            window = _current_window(local_hour, wake_h, sleep_h)
            if window is None:
                continue

            sent_today = store.get_todays_trigger_types(user_id, tz_str)

            if window not in sent_today:
                _generate_and_schedule(user_id, window)

            if window == "afternoon" and "random_caring" not in sent_today:
                if random.random() < 0.30:
                    _generate_and_schedule(user_id, "random_caring")

    except Exception:
        log.exception("daily window check failed")


def _check_conversation_followup() -> None:
    """
    Fires when user goes quiet mid-conversation:
      - Last user message was 20–90 minutes ago
      - There was a real back-and-forth in the last 2 hours
      - No proactive message sent in the last 45 minutes
      - Only once per conversation window (tracked via trigger type in sent_today)
    """
    from zoneinfo import ZoneInfo
    from app.services.supabase_service import get_supabase_service

    try:
        store = get_supabase_service()
        now_utc = datetime.now(UTC)

        for user_id in store.list_all_user_ids():
            minutes_since_last = _minutes_since(store.get_last_user_message_time(user_id))
            if minutes_since_last is None:
                continue
            if not (20 <= minutes_since_last <= 90):
                continue

            messages = store.list_messages(user_id)
            if not _was_in_conversation_recently(messages, window_minutes=120):
                continue

            # Don't stack follow-ups
            last_pro = store.get_last_proactive_time(user_id)
            if last_pro and _minutes_since(last_pro) < 45:
                continue

            user = store.find_user(user_id)
            tz_str = (user or {}).get("timezone") or "America/New_York"
            try:
                tz = ZoneInfo(tz_str)
            except Exception:
                tz = ZoneInfo("America/New_York")

            sent_today = store.get_todays_trigger_types(user_id, tz_str)
            if "conversation_followup" in sent_today:
                continue

            memories = store.memories_as_map(user_id)
            active_hours = store.get_recent_message_hours(user_id, tz_str)
            wake_h, sleep_h = _parse_wake_sleep(memories, active_hours)
            local_hour = now_utc.astimezone(ZoneInfo(tz_str)).hour
            if not _is_active_hour(local_hour, wake_h, sleep_h):
                continue

            _generate_and_schedule(
                user_id, "conversation_followup",
                {"minutes_silent": int(minutes_since_last)},
            )

    except Exception:
        log.exception("conversation followup check failed")


def _check_silence() -> None:
    """
    Fires when user has been completely absent for 24h+.
    Only once per 20h, only during active hours.
    """
    from zoneinfo import ZoneInfo
    from app.services.supabase_service import get_supabase_service

    try:
        store = get_supabase_service()
        now = datetime.now(UTC)

        for user_id in store.list_all_user_ids():
            last_msg = store.get_last_user_message_time(user_id)
            if last_msg is None:
                continue
            hours_silent = (now - last_msg).total_seconds() / 3600
            if hours_silent < 24:
                continue

            last_proactive = store.get_last_proactive_time(user_id)
            if last_proactive and (now - last_proactive).total_seconds() / 3600 < 20:
                continue

            user = store.find_user(user_id)
            tz_str = (user or {}).get("timezone") or "America/New_York"
            try:
                tz = ZoneInfo(tz_str)
            except Exception:
                tz = ZoneInfo("America/New_York")
            local_hour = now.astimezone(tz).hour
            memories = store.memories_as_map(user_id)
            active_hours = store.get_recent_message_hours(user_id, tz_str)
            wake_h, sleep_h = _parse_wake_sleep(memories, active_hours)
            if not _is_active_hour(local_hour, wake_h, sleep_h):
                continue

            _generate_and_schedule(user_id, "silence", {"hours": int(hours_silent)})

    except Exception:
        log.exception("silence check failed")


def _check_missing_you() -> None:
    """
    Spontaneous 'I miss you' — fires when:
      - Last message was 1–12 hours ago (gap, but not full silence)
      - Not in an active session (> 20 min since last message)
      - Only once per day, at 15% random chance per hourly check
      - Only during active hours
    """
    from zoneinfo import ZoneInfo
    from app.services.supabase_service import get_supabase_service

    try:
        store = get_supabase_service()
        now_utc = datetime.now(UTC)

        for user_id in store.list_all_user_ids():
            minutes_since_last = _minutes_since(store.get_last_user_message_time(user_id))
            if minutes_since_last is None:
                continue
            if not (60 <= minutes_since_last <= 720):  # 1h to 12h gap
                continue

            user = store.find_user(user_id)
            tz_str = (user or {}).get("timezone") or "America/New_York"
            try:
                tz = ZoneInfo(tz_str)
            except Exception:
                tz = ZoneInfo("America/New_York")

            sent_today = store.get_todays_trigger_types(user_id, tz_str)
            if "missing_you" in sent_today:
                continue

            local_hour = now_utc.astimezone(ZoneInfo(tz_str)).hour
            memories = store.memories_as_map(user_id)
            active_hours = store.get_recent_message_hours(user_id, tz_str)
            wake_h, sleep_h = _parse_wake_sleep(memories, active_hours)
            if not _is_active_hour(local_hour, wake_h, sleep_h):
                continue

            if random.random() < 0.15:
                _generate_and_schedule(user_id, "missing_you")

    except Exception:
        log.exception("missing_you check failed")


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------

def start_scheduler(tz: str = "America/New_York") -> None:
    global _scheduler
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.interval import IntervalTrigger
    except ImportError:
        log.warning("apscheduler not installed — proactive scheduler disabled")
        return

    _scheduler = BackgroundScheduler(timezone=tz)
    _scheduler.add_job(_check_daily_windows, IntervalTrigger(hours=1), id="daily_windows")
    _scheduler.add_job(_check_conversation_followup, IntervalTrigger(hours=1), id="conversation_followup")
    _scheduler.add_job(_check_silence, IntervalTrigger(hours=1), id="silence_check")
    _scheduler.add_job(_check_missing_you, IntervalTrigger(hours=1), id="missing_you")
    _scheduler.start()
    log.info("proactive scheduler started tz=%s", tz)


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler:
        _scheduler.shutdown(wait=False)
        _scheduler = None
