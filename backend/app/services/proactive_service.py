"""Proactive messaging: scheduled check-ins, silence detection, mood follow-up."""

import logging
import random
from datetime import UTC, datetime

log = logging.getLogger(__name__)

_scheduler = None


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


def _run_scheduled(trigger_type: str) -> None:
    from app.services.supabase_service import get_supabase_service

    try:
        store = get_supabase_service()
        for user_id in store.list_all_user_ids():
            _generate_and_schedule(user_id, trigger_type)
    except Exception:
        log.exception("scheduled job failed trigger=%s", trigger_type)


def _check_silence() -> None:
    """Send a nudge to users silent for 24+ hours (at most once per 20h)."""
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
            _generate_and_schedule(user_id, "silence", {"hours": int(hours_silent)})
    except Exception:
        log.exception("silence check failed")


def _maybe_random_caring() -> None:
    """30% chance: send a spontaneous caring message (runs daily at 2pm)."""
    if random.random() > 0.30:
        return
    from app.services.supabase_service import get_supabase_service

    try:
        store = get_supabase_service()
        for user_id in store.list_all_user_ids():
            _generate_and_schedule(user_id, "random_caring")
    except Exception:
        log.exception("random caring job failed")


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------


def start_scheduler(tz: str = "America/New_York") -> None:
    global _scheduler
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.cron import CronTrigger
        from apscheduler.triggers.interval import IntervalTrigger
    except ImportError:
        log.warning("apscheduler not installed — proactive scheduler disabled")
        return

    _scheduler = BackgroundScheduler(timezone=tz)
    _scheduler.add_job(
        _run_scheduled,
        CronTrigger(hour=8, minute=30, timezone=tz),
        args=["morning"],
        id="morning",
    )
    _scheduler.add_job(
        _run_scheduled,
        CronTrigger(hour=12, minute=15, timezone=tz),
        args=["afternoon"],
        id="afternoon",
    )
    _scheduler.add_job(
        _run_scheduled,
        CronTrigger(hour=21, minute=30, timezone=tz),
        args=["night"],
        id="night",
    )
    _scheduler.add_job(_check_silence, IntervalTrigger(hours=1), id="silence_check")
    _scheduler.add_job(
        _maybe_random_caring,
        CronTrigger(hour=14, minute=0, timezone=tz),
        id="random_caring",
    )
    _scheduler.start()
    log.info("proactive scheduler started tz=%s", tz)


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler:
        _scheduler.shutdown(wait=False)
        _scheduler = None
