from app.config import get_settings
from tests.conftest import DEV_USER_ID

BANNED_PHRASES = ("作为一个AI",)


def test_generate_morning_checkin(client):
    response = client.post(
        "/check-in/generate",
        json={"user_id": DEV_USER_ID, "time_of_day": "morning"},
    )
    assert response.status_code == 200
    assert response.json()["message"]


def test_generate_afternoon_checkin(client):
    response = client.post(
        "/check-in/generate",
        json={"user_id": DEV_USER_ID, "time_of_day": "afternoon"},
    )
    assert response.status_code == 200
    assert response.json()["message"]


def test_generate_night_checkin(client):
    response = client.post(
        "/check-in/generate",
        json={"user_id": DEV_USER_ID, "time_of_day": "night"},
    )
    assert response.status_code == 200
    msg = response.json()["message"]
    assert "晚安" in msg or "睡" in msg


def test_checkin_uses_preferred_name(client):
    response = client.post(
        "/check-in/generate",
        json={"user_id": DEV_USER_ID, "time_of_day": "morning"},
    )
    assert "老婆" in response.json()["message"]


def test_checkin_under_length_limit(client):
    response = client.post(
        "/check-in/generate",
        json={"user_id": DEV_USER_ID, "time_of_day": "morning"},
    )
    message = response.json()["message"]
    assert len(message) <= get_settings().checkin_max_length
    for phrase in BANNED_PHRASES:
        assert phrase not in message
