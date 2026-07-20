"""Tests for Reflection Studio endpoints."""

import pytest
from tests.conftest import DEV_USER_ID

JOURNEY = "limiting_belief"


# ---------------------------------------------------------------------------
# Session lifecycle
# ---------------------------------------------------------------------------


def test_create_session_returns_opening_question(client):
    res = client.post(
        "/reflection/sessions",
        json={"user_id": DEV_USER_ID, "journey_type": JOURNEY},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["journey_type"] == JOURNEY
    assert body["status"] == "active"
    assert body["opening_question"]
    assert len(body["messages"]) == 1
    assert body["messages"][0]["role"] == "assistant"


def test_get_session(client):
    session_id = client.post(
        "/reflection/sessions",
        json={"user_id": DEV_USER_ID, "journey_type": JOURNEY},
    ).json()["id"]

    res = client.get(f"/reflection/sessions/{session_id}")
    assert res.status_code == 200
    assert res.json()["id"] == session_id


def test_get_session_not_found(client):
    res = client.get("/reflection/sessions/00000000-0000-0000-0000-000000000000")
    assert res.status_code == 404


def test_send_message_returns_question(client):
    session_id = client.post(
        "/reflection/sessions",
        json={"user_id": DEV_USER_ID, "journey_type": JOURNEY},
    ).json()["id"]

    res = client.post(
        f"/reflection/sessions/{session_id}/messages",
        json={"user_id": DEV_USER_ID, "content": "I felt stuck during an interview."},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["question"] is not None
    assert body["is_ready_for_hypothesis"] is False
    assert body["hypothesis"] is None


def test_send_messages_eventually_yields_hypothesis(client):
    session_id = client.post(
        "/reflection/sessions",
        json={"user_id": DEV_USER_ID, "journey_type": JOURNEY},
    ).json()["id"]

    # Mock returns hypothesis after 4 user messages
    for i in range(4):
        res = client.post(
            f"/reflection/sessions/{session_id}/messages",
            json={"user_id": DEV_USER_ID, "content": f"answer {i}"},
        )
        assert res.status_code == 200

    body = res.json()
    assert body["is_ready_for_hypothesis"] is True
    assert body["hypothesis"] is not None
    hyp = body["hypothesis"]
    assert hyp["statement"]
    assert isinstance(hyp["evidence"], list)
    assert isinstance(hyp["counter_evidence"], list)
    assert isinstance(hyp["alternative_explanations"], list)
    assert hyp["confidence"] in ("low", "medium", "high")
    assert hyp["user_response"] == "not_reviewed"


def test_send_message_to_stopped_session_returns_409(client):
    session_id = client.post(
        "/reflection/sessions",
        json={"user_id": DEV_USER_ID, "journey_type": JOURNEY},
    ).json()["id"]

    client.post(f"/reflection/sessions/{session_id}/stop")

    res = client.post(
        f"/reflection/sessions/{session_id}/messages",
        json={"user_id": DEV_USER_ID, "content": "hello"},
    )
    assert res.status_code == 409


# ---------------------------------------------------------------------------
# Session controls
# ---------------------------------------------------------------------------


def test_pause_session(client):
    session_id = client.post(
        "/reflection/sessions",
        json={"user_id": DEV_USER_ID, "journey_type": JOURNEY},
    ).json()["id"]

    res = client.post(f"/reflection/sessions/{session_id}/pause")
    assert res.status_code == 204

    status = client.get(f"/reflection/sessions/{session_id}").json()["status"]
    assert status == "paused"


def test_stop_session(client):
    session_id = client.post(
        "/reflection/sessions",
        json={"user_id": DEV_USER_ID, "journey_type": JOURNEY},
    ).json()["id"]

    res = client.post(f"/reflection/sessions/{session_id}/stop")
    assert res.status_code == 204

    status = client.get(f"/reflection/sessions/{session_id}").json()["status"]
    assert status == "stopped"


# ---------------------------------------------------------------------------
# Hypothesis confirm / reject
# ---------------------------------------------------------------------------


def _get_hypothesis_id(client) -> tuple[str, str]:
    """Create a session, send 4 messages to trigger hypothesis, return (session_id, hyp_id)."""
    session_id = client.post(
        "/reflection/sessions",
        json={"user_id": DEV_USER_ID, "journey_type": JOURNEY},
    ).json()["id"]

    last = None
    for i in range(4):
        last = client.post(
            f"/reflection/sessions/{session_id}/messages",
            json={"user_id": DEV_USER_ID, "content": f"answer {i}"},
        ).json()

    hyp_id = last["hypothesis"]["id"]
    return session_id, hyp_id


def test_confirm_hypothesis(client):
    session_id, hyp_id = _get_hypothesis_id(client)
    res = client.post(
        f"/reflection/sessions/{session_id}/hypotheses/{hyp_id}/confirm",
        json={"user_id": DEV_USER_ID},
    )
    assert res.status_code == 200
    assert res.json()["user_response"] == "confirmed"

    status = client.get(f"/reflection/sessions/{session_id}").json()["status"]
    assert status == "completed"


def test_reject_hypothesis(client):
    session_id, hyp_id = _get_hypothesis_id(client)
    res = client.post(
        f"/reflection/sessions/{session_id}/hypotheses/{hyp_id}/reject",
        json={"user_id": DEV_USER_ID},
    )
    assert res.status_code == 200
    assert res.json()["user_response"] == "rejected"


# ---------------------------------------------------------------------------
# Insights
# ---------------------------------------------------------------------------


def test_confirmed_insight_appears_in_list(client):
    session_id, hyp_id = _get_hypothesis_id(client)
    client.post(
        f"/reflection/sessions/{session_id}/hypotheses/{hyp_id}/confirm",
        json={"user_id": DEV_USER_ID},
    )
    res = client.get("/reflection/insights", params={"user_id": DEV_USER_ID})
    assert res.status_code == 200
    ids = [i["id"] for i in res.json()["insights"]]
    assert hyp_id in ids


def test_rejected_insight_not_in_list(client):
    session_id, hyp_id = _get_hypothesis_id(client)
    client.post(
        f"/reflection/sessions/{session_id}/hypotheses/{hyp_id}/reject",
        json={"user_id": DEV_USER_ID},
    )
    res = client.get("/reflection/insights", params={"user_id": DEV_USER_ID})
    ids = [i["id"] for i in res.json()["insights"]]
    assert hyp_id not in ids


def test_delete_insight(client):
    session_id, hyp_id = _get_hypothesis_id(client)
    client.post(
        f"/reflection/sessions/{session_id}/hypotheses/{hyp_id}/confirm",
        json={"user_id": DEV_USER_ID},
    )
    res = client.delete(f"/reflection/insights/{hyp_id}", params={"user_id": DEV_USER_ID})
    assert res.status_code == 204

    ids = [i["id"] for i in client.get(
        "/reflection/insights", params={"user_id": DEV_USER_ID}
    ).json()["insights"]]
    assert hyp_id not in ids


# ---------------------------------------------------------------------------
# Mood history
# ---------------------------------------------------------------------------


def _make_mood(client, score: int = 3) -> dict:
    return client.post(
        "/mood",
        json={
            "user_id": DEV_USER_ID,
            "mood_score": score,
            "anxiety_source": "work",
            "desired_support": "comfort",
        },
    ).json()


def test_mood_history_returns_entries(client):
    _make_mood(client, 3)
    _make_mood(client, 4)
    res = client.get("/mood/history", params={"user_id": DEV_USER_ID})
    assert res.status_code == 200
    assert len(res.json()["entries"]) >= 2


def test_mood_history_limit(client):
    for _ in range(5):
        _make_mood(client)
    res = client.get("/mood/history", params={"user_id": DEV_USER_ID, "limit": 2})
    assert len(res.json()["entries"]) == 2


def test_delete_mood_entry(client):
    entry = _make_mood(client)
    entry_id = entry["id"]
    res = client.delete(f"/mood/{entry_id}", params={"user_id": DEV_USER_ID})
    assert res.status_code == 204


def test_mood_structure(client):
    res = client.post(
        "/mood/structure",
        json={"user_id": DEV_USER_ID, "text": "I feel anxious waiting for results."},
    )
    assert res.status_code == 200
    body = res.json()
    assert "ai_structure" in body
    assert body["ai_structure"]["possible_trigger"] == "mock trigger"
