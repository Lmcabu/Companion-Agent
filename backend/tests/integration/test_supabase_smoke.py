import os
from uuid import uuid4

import pytest

from app.services.supabase_service import SupabasePersistence

pytestmark = pytest.mark.integration

DEV_USER_ID = os.getenv(
    "DEV_USER_ID", "00000000-0000-4000-8000-000000000001"
)


def _supabase_configured() -> bool:
    return bool(
        os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    )


@pytest.fixture
def supabase_store() -> SupabasePersistence:
    return SupabasePersistence(
        os.environ["SUPABASE_URL"],
        os.environ["SUPABASE_SERVICE_ROLE_KEY"],
    )


@pytest.mark.skipif(
    not _supabase_configured(),
    reason="SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY not set",
)
def test_read_seeded_dev_user(supabase_store: SupabasePersistence):
    user = supabase_store.find_user(DEV_USER_ID)
    assert user is not None
    assert user["id"] == DEV_USER_ID


@pytest.mark.skipif(
    not _supabase_configured(),
    reason="SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY not set",
)
def test_read_seeded_memories(supabase_store: SupabasePersistence):
    memory_map = supabase_store.memories_as_map(DEV_USER_ID)
    # Full dev seed (seed_memories.sql)
    if "profile.preferred_address" in memory_map:
        assert "老婆" in memory_map["profile.preferred_address"]
        assert "agent.default_style" in memory_map
        assert "mode.anxious_mode" in memory_map
    else:
        # Legacy minimal seed (seed.sql only)
        assert memory_map.get("preferred_name") == "老婆"


@pytest.mark.skipif(
    not _supabase_configured(),
    reason="SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY not set",
)
def test_insert_user_message(supabase_store: SupabasePersistence):
    marker = f"smoke-user-{uuid4()}"
    before = len(supabase_store.list_messages(DEV_USER_ID))
    supabase_store.save_chat_turn(
        user_id=DEV_USER_ID,
        user_content=marker,
        assistant_content=f"smoke-assistant-{uuid4()}",
        mode="normal_mode",
    )
    messages = supabase_store.list_messages(DEV_USER_ID)
    assert len(messages) == before + 2
    user_msgs = [m for m in messages if m["role"] == "user" and m["content"] == marker]
    assert len(user_msgs) == 1


@pytest.mark.skipif(
    not _supabase_configured(),
    reason="SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY not set",
)
def test_insert_assistant_message(supabase_store: SupabasePersistence):
    marker = f"smoke-assistant-{uuid4()}"
    supabase_store.save_chat_turn(
        user_id=DEV_USER_ID,
        user_content=f"smoke-user-{uuid4()}",
        assistant_content=marker,
        mode="anxious_mode",
    )
    messages = supabase_store.list_messages(DEV_USER_ID)
    assistant_msgs = [
        m for m in messages if m["role"] == "assistant" and m["content"] == marker
    ]
    assert len(assistant_msgs) == 1
    assert assistant_msgs[0]["mode"] == "anxious_mode"


@pytest.mark.skipif(
    not _supabase_configured(),
    reason="SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY not set",
)
def test_create_mood_log(supabase_store: SupabasePersistence):
    note = f"smoke-mood-{uuid4()}"
    row = supabase_store.create_mood_log(
        {
            "user_id": DEV_USER_ID,
            "mood_score": 3,
            "anxiety_source": "work",
            "desired_support": "comfort",
            "note": note,
        }
    )
    assert row["mood_score"] == 3
    assert row["note"] == note


@pytest.mark.skipif(
    not _supabase_configured(),
    reason="SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY not set",
)
def test_read_latest_mood_log(supabase_store: SupabasePersistence):
    note = f"smoke-latest-{uuid4()}"
    supabase_store.create_mood_log(
        {
            "user_id": DEV_USER_ID,
            "mood_score": 2,
            "anxiety_source": "future",
            "desired_support": "sleep",
            "note": note,
        }
    )
    latest = supabase_store.get_latest_mood(DEV_USER_ID)
    assert latest is not None
    assert latest["note"] == note
    assert latest["mood_score"] == 2
    assert latest["desired_support"] == "sleep"
