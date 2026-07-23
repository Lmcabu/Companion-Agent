"""Tests for proactive_service helpers and InMemorySupabaseService new methods."""

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

from app.services.proactive_service import (
    _check_daily_windows,
    _check_silence,
    _current_window,
    _is_active_hour,
    _parse_wake_sleep,
)
from app.services.supabase_service import InMemorySupabaseService
from tests.conftest import DEV_USER_ID


# ---------------------------------------------------------------------------
# _parse_wake_sleep
# ---------------------------------------------------------------------------


def test_parse_wake_sleep_from_memories():
    memories = {"daily.wake_time": "07:30", "daily.sleep_time": "23:00"}
    wake, sleep = _parse_wake_sleep(memories, [])
    assert wake == 7
    assert sleep == 23


def test_parse_wake_sleep_from_active_hours():
    # active hours: mostly 9-22, wake inferred ~9, sleep ~22
    hours = [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22] * 2
    wake, sleep = _parse_wake_sleep({}, hours)
    assert 8 <= wake <= 11
    assert 20 <= sleep <= 23


def test_parse_wake_sleep_defaults_when_no_data():
    wake, sleep = _parse_wake_sleep({}, [])
    assert wake == 8
    assert sleep == 23


def test_parse_wake_sleep_memories_override_inferred():
    hours = [6, 7, 8, 9, 10] * 3  # would infer early wake
    memories = {"daily.wake_time": "09:00"}
    wake, _ = _parse_wake_sleep(memories, hours)
    assert wake == 9


def test_parse_wake_sleep_bad_memory_value_falls_back():
    memories = {"daily.wake_time": "not-a-time", "daily.sleep_time": ""}
    wake, sleep = _parse_wake_sleep(memories, [])
    assert wake == 8
    assert sleep == 23


# ---------------------------------------------------------------------------
# _current_window
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "local_hour,wake_h,sleep_h,expected",
    [
        (8, 8, 23, "morning"),    # right at wake
        (9, 8, 23, "morning"),    # 1h after wake
        (10, 8, 23, None),        # past morning window
        (12, 8, 23, "afternoon"),
        (13, 8, 23, "afternoon"),
        (14, 8, 23, None),        # past afternoon window
        (20, 8, 23, "night"),
        (21, 8, 23, "night"),
        (22, 8, 23, None),        # at sleep, past night window
        (3, 8, 23, None),         # sleeping
        # Late sleeper: wake=10, sleep=02 (2am → 26 not valid, just 1)
        (10, 10, 1, "morning"),
        (13, 10, 1, "afternoon"),
    ],
)
def test_current_window(local_hour, wake_h, sleep_h, expected):
    assert _current_window(local_hour, wake_h, sleep_h) == expected


# ---------------------------------------------------------------------------
# _is_active_hour
# ---------------------------------------------------------------------------


def test_is_active_hour_inside():
    assert _is_active_hour(10, 8, 23) is True


def test_is_active_hour_at_wake():
    assert _is_active_hour(8, 8, 23) is True


def test_is_active_hour_before_wake():
    assert _is_active_hour(6, 8, 23) is False


def test_is_active_hour_at_sleep():
    assert _is_active_hour(23, 8, 23) is False


def test_is_active_hour_after_sleep():
    assert _is_active_hour(2, 8, 23) is False


# ---------------------------------------------------------------------------
# InMemorySupabaseService.get_todays_trigger_types
# ---------------------------------------------------------------------------


def test_get_todays_trigger_types_empty():
    store = InMemorySupabaseService()
    result = store.get_todays_trigger_types(DEV_USER_ID, "America/New_York")
    assert result == set()


def test_get_todays_trigger_types_includes_todays():
    store = InMemorySupabaseService()
    store._user_ids.add(DEV_USER_ID)
    store._scheduled.append(
        {
            "id": "abc",
            "user_id": DEV_USER_ID,
            "trigger_type": "morning",
            "status": "pending",
            "created_at": datetime.now(UTC),
            "content": "[]",
            "context": {},
        }
    )
    result = store.get_todays_trigger_types(DEV_USER_ID, "America/New_York")
    assert "morning" in result


def test_get_todays_trigger_types_excludes_yesterdays():
    store = InMemorySupabaseService()
    store._user_ids.add(DEV_USER_ID)
    store._scheduled.append(
        {
            "id": "abc",
            "user_id": DEV_USER_ID,
            "trigger_type": "morning",
            "status": "sent",
            "created_at": datetime.now(UTC) - timedelta(days=2),
            "content": "[]",
            "context": {},
        }
    )
    result = store.get_todays_trigger_types(DEV_USER_ID, "America/New_York")
    assert "morning" not in result


def test_get_todays_trigger_types_multiple():
    store = InMemorySupabaseService()
    store._user_ids.add(DEV_USER_ID)
    now = datetime.now(UTC)
    for trigger in ("morning", "afternoon"):
        store._scheduled.append(
            {
                "id": trigger,
                "user_id": DEV_USER_ID,
                "trigger_type": trigger,
                "status": "sent",
                "created_at": now,
                "content": "[]",
                "context": {},
            }
        )
    result = store.get_todays_trigger_types(DEV_USER_ID, "America/New_York")
    assert result == {"morning", "afternoon"}


# ---------------------------------------------------------------------------
# InMemorySupabaseService.get_recent_message_hours
# ---------------------------------------------------------------------------


def test_get_recent_message_hours_empty():
    store = InMemorySupabaseService()
    assert store.get_recent_message_hours(DEV_USER_ID, "America/New_York") == []


def test_get_recent_message_hours_returns_local_hours():
    store = InMemorySupabaseService()
    # UTC 14:00 = New York 10:00 (EST, UTC-4 in summer / UTC-5 in winter)
    # Use a fixed known UTC time that maps to a predictable local hour
    store._messages[DEV_USER_ID] = [
        {
            "role": "user",
            "content": "hi",
            "created_at": datetime(2025, 1, 15, 14, 0, tzinfo=UTC),  # 9am EST (UTC-5)
        },
        {
            "role": "assistant",
            "content": "hi back",
            "created_at": datetime(2025, 1, 15, 15, 0, tzinfo=UTC),
        },
    ]
    hours = store.get_recent_message_hours(DEV_USER_ID, "America/New_York", days=999)
    assert hours == [9]  # only user messages; 14 UTC = 9 EST


def test_get_recent_message_hours_excludes_old():
    store = InMemorySupabaseService()
    store._messages[DEV_USER_ID] = [
        {
            "role": "user",
            "content": "old",
            "created_at": datetime.now(UTC) - timedelta(days=30),
        }
    ]
    hours = store.get_recent_message_hours(DEV_USER_ID, "America/New_York", days=14)
    assert hours == []


# ---------------------------------------------------------------------------
# _check_daily_windows integration (with mocked store and OpenAI)
# ---------------------------------------------------------------------------


def _make_store(trigger_types_today: set[str], local_hour: int):
    """Build a mock store that simulates a user at the given local hour."""
    store = MagicMock()
    store.list_all_user_ids.return_value = [DEV_USER_ID]
    store.find_user.return_value = {"timezone": "UTC"}
    store.memories_as_map.return_value = {
        "daily.wake_time": "8:00",
        "daily.sleep_time": "23:00",
    }
    store.get_recent_message_hours.return_value = []
    store.get_todays_trigger_types.return_value = trigger_types_today
    store.get_latest_mood.return_value = None
    # No prior messages → session guard skips cleanly
    store.get_last_user_message_time.return_value = None
    store.list_messages.return_value = []
    store.get_last_proactive_time.return_value = None
    return store


@patch("app.services.proactive_service.datetime")
@patch("app.services.supabase_service.get_supabase_service")
def test_check_daily_windows_fires_morning(mock_get_store, mock_dt):
    # 08:30 UTC = morning window for wake=8
    mock_dt.now.return_value = datetime(2025, 1, 15, 8, 30, tzinfo=UTC)
    store = _make_store(set(), local_hour=8)
    mock_get_store.return_value = store

    with patch("app.services.proactive_service._generate_and_schedule") as mock_gen:
        with patch("app.services.supabase_service.get_supabase_service", return_value=store):
            _check_daily_windows()
        calls = [c.args[1] for c in mock_gen.call_args_list]
        assert "morning" in calls


@patch("app.services.proactive_service.datetime")
def test_check_daily_windows_skips_if_already_sent(mock_dt):
    mock_dt.now.return_value = datetime(2025, 1, 15, 8, 30, tzinfo=UTC)
    store = _make_store({"morning"}, local_hour=8)

    with patch("app.services.proactive_service._generate_and_schedule") as mock_gen:
        with patch("app.services.supabase_service.get_supabase_service", return_value=store):
            _check_daily_windows()
        calls = [c.args[1] for c in mock_gen.call_args_list]
        assert "morning" not in calls


@patch("app.services.proactive_service.datetime")
def test_check_daily_windows_no_fire_outside_windows(mock_dt):
    # 11:00 UTC — between morning (8-10) and afternoon (12-14) windows
    mock_dt.now.return_value = datetime(2025, 1, 15, 11, 0, tzinfo=UTC)
    store = _make_store(set(), local_hour=11)

    with patch("app.services.proactive_service._generate_and_schedule") as mock_gen:
        with patch("app.services.supabase_service.get_supabase_service", return_value=store):
            _check_daily_windows()
        assert mock_gen.call_count == 0


# ---------------------------------------------------------------------------
# _check_silence respects active hours
# ---------------------------------------------------------------------------


@patch("app.services.proactive_service.datetime")
def test_check_silence_skips_during_sleep(mock_dt):
    # User last messaged 30h ago; it's 3am UTC (timezone=UTC, wake=8) → skip
    now = datetime(2025, 1, 15, 3, 0, tzinfo=UTC)
    mock_dt.now.return_value = now

    store = MagicMock()
    store.list_all_user_ids.return_value = [DEV_USER_ID]
    store.get_last_user_message_time.return_value = now - timedelta(hours=30)
    store.get_last_proactive_time.return_value = now - timedelta(hours=25)
    store.find_user.return_value = {"timezone": "UTC"}
    store.memories_as_map.return_value = {
        "daily.wake_time": "8:00",
        "daily.sleep_time": "23:00",
    }
    store.get_recent_message_hours.return_value = []

    with patch("app.services.proactive_service._generate_and_schedule") as mock_gen:
        with patch("app.services.supabase_service.get_supabase_service", return_value=store):
            _check_silence()
        assert mock_gen.call_count == 0
