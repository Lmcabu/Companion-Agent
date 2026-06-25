from app.services.openai_service import OpenAIService


def test_sanitize_reply_strips_instruction_leak():
    service = OpenAIService(api_key="test-key")
    leaked = (
        'Call the user "老婆" by default. Do not call her "宝宝" unless she '
        "explicitly asks in the current conversation., 没问题，老婆！"
    )
    reply = service._sanitize_reply(leaked, {"preferred_name": "老婆"})
    assert reply == "没问题，老婆！"
    assert "Call the user" not in reply
