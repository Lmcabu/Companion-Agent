from tests.conftest import DEV_USER_ID, MockOpenAIService


def test_create_memory(client):
    response = client.post(
        "/memory",
        json={
            "user_id": DEV_USER_ID,
            "memory_key": "pet_name",
            "memory_value": "咪咪",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["memory_key"] == "pet_name"
    assert data["memory_value"] == "咪咪"


def test_get_memories(client, memory_store):
    client.post(
        "/memory",
        json={
            "user_id": DEV_USER_ID,
            "memory_key": "pet_name",
            "memory_value": "咪咪",
        },
    )
    response = client.get("/memory", params={"user_id": DEV_USER_ID})
    assert response.status_code == 200
    keys = {m["memory_key"] for m in response.json()["memories"]}
    assert "preferred_name" in keys
    assert "pet_name" in keys


def test_chat_loads_memories_before_prompt(client, memory_store, mock_openai):
    captured: list[dict] = []
    original = MockOpenAIService.generate_reply_bubbles

    def spy_bubbles(**kwargs):
        captured.append(kwargs)
        return original(mock_openai, **kwargs)

    mock_openai.generate_reply_bubbles = spy_bubbles  # type: ignore[method-assign]

    client.post(
        "/chat",
        json={"user_id": DEV_USER_ID, "message": "嗨"},
    )
    assert captured
    memories = captured[0]["memories"]
    assert memories.get("preferred_name") == "老婆" or "老婆" in str(memories)
