import os

import pytest

from app.services.openai_service import BANNED_PHRASES, OpenAIService

pytestmark = pytest.mark.integration


@pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY"),
    reason="OPENAI_API_KEY not set",
)
def test_openai_reply_smoke():
    service = OpenAIService(api_key=os.environ["OPENAI_API_KEY"])
    reply = service.generate_reply(
        user_message="老公我焦虑",
        mode="anxious_mode",
        memories={
            "preferred_name": "老婆",
            "tone": "stable boyfriend, warm, direct, lightly humorous",
            "avoid": "robotic analysis, generic therapy tone",
        },
        latest_mood=None,
        recent_messages=[],
    )
    assert reply
    assert "老婆" in reply
    for phrase in BANNED_PHRASES:
        assert phrase not in reply
