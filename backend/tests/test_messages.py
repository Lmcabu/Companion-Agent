from tests.conftest import DEV_USER_ID


def test_list_messages_empty(client):
    response = client.get("/messages", params={"user_id": DEV_USER_ID})
    assert response.status_code == 200
    assert response.json()["messages"] == []


def test_list_messages_after_chat(client, memory_store):
    client.post(
        "/chat",
        json={"user_id": DEV_USER_ID, "message": "你好"},
    )
    response = client.get("/messages", params={"user_id": DEV_USER_ID})
    assert response.status_code == 200
    messages = response.json()["messages"]
    # mock returns 2 bubbles → 1 user + 2 assistant rows
    assert len(messages) == 3
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "你好"
    assert all(m["role"] == "assistant" for m in messages[1:])
    assert all(m["content"] for m in messages[1:])
    assert all(m["mode"] == "normal_mode" for m in messages[1:])
