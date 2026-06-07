from tests.conftest import DEV_USER_ID, MockOpenAIService


def test_create_valid_mood_log(client):
    response = client.post(
        "/mood",
        json={
            "user_id": DEV_USER_ID,
            "mood_score": 3,
            "anxiety_source": "work",
            "desired_support": "comfort",
            "note": "面试前有点紧张",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["mood_score"] == 3
    assert data["anxiety_source"] == "work"


def test_reject_invalid_mood_score(client):
    response = client.post(
        "/mood",
        json={
            "user_id": DEV_USER_ID,
            "mood_score": 6,
            "anxiety_source": "work",
            "desired_support": "comfort",
        },
    )
    assert response.status_code == 422


def test_get_latest_mood(client):
    client.post(
        "/mood",
        json={
            "user_id": DEV_USER_ID,
            "mood_score": 2,
            "anxiety_source": "future",
            "desired_support": "comfort",
        },
    )
    client.post(
        "/mood",
        json={
            "user_id": DEV_USER_ID,
            "mood_score": 4,
            "anxiety_source": "work",
            "desired_support": "action",
        },
    )
    response = client.get("/mood/latest", params={"user_id": DEV_USER_ID})
    assert response.status_code == 200
    assert response.json()["mood_score"] == 4


def test_chat_includes_latest_mood_context(client, mock_openai):
    client.post(
        "/mood",
        json={
            "user_id": DEV_USER_ID,
            "mood_score": 2,
            "anxiety_source": "work",
            "desired_support": "comfort",
            "note": "很累",
        },
    )
    captured: list[dict] = []
    original = MockOpenAIService.generate_reply_bubbles

    def spy_bubbles(**kwargs):
        captured.append(kwargs)
        return original(mock_openai, **kwargs)

    mock_openai.generate_reply_bubbles = spy_bubbles  # type: ignore[method-assign]

    client.post(
        "/chat",
        json={"user_id": DEV_USER_ID, "message": "聊聊"},
    )
    assert captured
    mood = captured[0]["latest_mood"]
    assert mood is not None
    assert mood.get("mood_score") == 2 or mood.get("anxiety_source") == "work"
    assert mood.get("note") == "很累"
