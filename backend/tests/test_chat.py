from tests.conftest import DEV_USER_ID

BANNED_PHRASES = ("作为一个AI",)


def test_chat_rejects_empty_message(client):
    response = client.post(
        "/chat",
        json={"user_id": DEV_USER_ID, "message": "   "},
    )
    assert response.status_code == 400


def test_chat_returns_reply_with_mock_openai(client):
    response = client.post(
        "/chat",
        json={"user_id": DEV_USER_ID, "message": "今天有点累"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "reply" in data
    assert data["reply"]
    assert "老婆" in data["reply"]
    assert "bubbles" in data
    assert isinstance(data["bubbles"], list)
    assert len(data["bubbles"]) >= 1
    for phrase in BANNED_PHRASES:
        assert phrase not in data["reply"]


def test_chat_returns_detected_mode(client):
    response = client.post(
        "/chat",
        json={"user_id": DEV_USER_ID, "message": "今天好焦虑"},
    )
    assert response.status_code == 200
    assert response.json()["mode"] == "anxious_mode"


def test_chat_saves_user_and_assistant_messages(client, memory_store):
    client.post(
        "/chat",
        json={"user_id": DEV_USER_ID, "message": "你好"},
    )
    messages = memory_store.list_messages(DEV_USER_ID)
    # mock returns 2 bubbles → 1 user row + 2 assistant rows
    assert len(messages) == 3
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "你好"
    assert all(m["role"] == "assistant" for m in messages[1:])
