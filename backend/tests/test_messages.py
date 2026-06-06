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
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "你好"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"]
    assert messages[1]["mode"] == "normal_mode"
