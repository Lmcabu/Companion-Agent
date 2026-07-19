"""Proactive messaging: behavior-driven check-ins, silence detection, mood follow-up."""

import logging
import random
from datetime import UTC, datetime

log = logging.getLogger(__name__)

_scheduler = None

_DAILY_WINDOWS = ("morning", "afternoon", "night")


# ---------------------------------------------------------------------------
# Window helpers
# ---------------------------------------------------------------------------


def _parse_wake_sleep(memories: dict, active_hours: list[int]) -> tuple[int, int]:
    """Return (wake_hour, sleep_hour) from memories, falling back to message history."""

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
            # 10th-percentile hour as proxy for wake time
            wake_h = sorted_h[max(0, len(sorted_h) // 10)]
        if sleep_h is None:
            # 95th-percentile hour as proxy for sleep time
            sleep_h = sorted_h[min(len(sorted_h) - 1, int(len(sorted_h) * 0.95))]

    return (wake_h or 8), (sleep_h or 23)


def _current_window(local_hour: int, wake_h: int, sleep_h: int) -> str | None:
    """
    morning  : wake_h  .. wake_h+2  (first 2 hours after waking)
    afternoon: midday window (12..14 or shifted if wake is late)
    night    : sleep_h-3 .. sleep_h-1  (wind-down before sleep)
    """
    morning_start = wake_h
    morning_end = wake_h + 2

    afternoon_start = max(12, wake_h + 3)
    afternoon_end = afternoon_start + 2

    night_start = sleep_h - 3
    night_end = sleep_h - 1

    if morning_start <= local_hour < morning_end:
        return "morning"
    if afternoon_start <= local_hour < afternoon_end:
        return "afternoon"
    if night_start <= local_hour < night_end:
        return "night"
    return None


def _is_active_hour(local_hour: int, wake_h: int, sleep_h: int) -> bool:
    return wake_h <= local_hour < sleep_h


# ---------------------------------------------------------------------------
# Generation helpers
# ---------------------------------------------------------------------------


def _generate_and_schedule(
    user_id: str, trigger_type: str, context: dict | None = None
) -> None:
    from app.services.openai_service import OpenAIService
    from app.services.supabase_service import get_supabase_service

    store = get_supabase_service()
    openai = OpenAIService()
    context = context or {}

    memories = store.memories_as_map(user_id)
    latest_mood = store.get_latest_mood(user_id)

    try:
        bubbles = openai.generate_proactive_bubbles(
            trigger_type=trigger_type,
            context=context,
            memories=memories,
            latest_mood=latest_mood,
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
        "scheduled proactive message user=%s trigger=%s bubbles=%d",
        user_id,
        trigger_type,
        len(bubbles),
    )


# ---------------------------------------------------------------------------
# Scheduler jobs
# ---------------------------------------------------------------------------


def _check_daily_windows() -> None:
    """
    Runs every hour. For each user, checks whether the current local time falls
    in a morning/afternoon/night window and fires at most once per window per day.
    Also randomly fires a caring message (~30%) during the afternoon window.
    """
    from zoneinfo import ZoneInfo

    from app.services.supabase_service import get_supabase_service

    try:
        store = get_supabase_service()
        now_utc = datetime.now(UTC)

        for user_id in store.list_all_user_ids():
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


def _check_silence() -> None:
    """Send a nudge to users silent for 24+ hours (at most once per 20h, only during active hours)."""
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

            # Don't nudge during sleeping hours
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
    _scheduler.add_job(
        _check_daily_windows,
        IntervalTrigger(hours=1),
        id="daily_windows",
    )
    _scheduler.add_job(
        _check_silence,
        IntervalTrigger(hours=1),
        id="silence_check",
    )
    _scheduler.start()
    log.info("proactive scheduler started tz=%s", tz)


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler:
        _scheduler.shutdown(wait=False)
        _scheduler = None
