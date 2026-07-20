"""Tests for Planwise and Phase 2 endpoints."""

from tests.conftest import DEV_USER_ID


# ---------------------------------------------------------------------------
# Planwise directions
# ---------------------------------------------------------------------------


def _create_direction(client, text="找到感觉可持续的工作") -> dict:
    return client.post(
        "/planwise/directions",
        json={"user_id": DEV_USER_ID, "direction": text},
    ).json()


def test_create_direction(client):
    res = client.post(
        "/planwise/directions",
        json={
            "user_id": DEV_USER_ID,
            "direction": "找到感觉可持续的工作",
            "user_defined_meaning": "不再每天耗尽自己",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["direction"] == "找到感觉可持续的工作"
    assert body["user_defined_meaning"] == "不再每天耗尽自己"
    assert body["status"] == "active"


def test_list_directions(client):
    _create_direction(client, "方向A")
    _create_direction(client, "方向B")
    res = client.get("/planwise/directions", params={"user_id": DEV_USER_ID})
    assert res.status_code == 200
    assert len(res.json()["directions"]) >= 2


def test_update_direction_status(client):
    d = _create_direction(client)
    res = client.patch(
        f"/planwise/directions/{d['id']}",
        params={"user_id": DEV_USER_ID},
        json={"status": "paused"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "paused"


def test_delete_direction(client):
    d = _create_direction(client)
    res = client.delete(f"/planwise/directions/{d['id']}", params={"user_id": DEV_USER_ID})
    assert res.status_code == 204


def test_delete_direction_not_found(client):
    res = client.delete(
        "/planwise/directions/00000000-0000-0000-0000-000000000000",
        params={"user_id": DEV_USER_ID},
    )
    assert res.status_code == 404


# ---------------------------------------------------------------------------
# Planwise experiments
# ---------------------------------------------------------------------------


def test_create_experiment(client):
    d = _create_direction(client)
    res = client.post(
        f"/planwise/directions/{d['id']}/experiments",
        json={"user_id": DEV_USER_ID, "description": "花五分钟写一个可能的方向。"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["description"] == "花五分钟写一个可能的方向。"
    assert body["status"] == "not_started"
    assert body["optional"] is True


def test_list_experiments(client):
    d = _create_direction(client)
    client.post(
        f"/planwise/directions/{d['id']}/experiments",
        json={"user_id": DEV_USER_ID, "description": "选项A"},
    )
    client.post(
        f"/planwise/directions/{d['id']}/experiments",
        json={"user_id": DEV_USER_ID, "description": "选项B"},
    )
    res = client.get(f"/planwise/directions/{d['id']}/experiments")
    assert res.status_code == 200
    assert len(res.json()) == 2


def test_update_experiment_status_and_reflection(client):
    d = _create_direction(client)
    e = client.post(
        f"/planwise/directions/{d['id']}/experiments",
        json={"user_id": DEV_USER_ID, "description": "小实验"},
    ).json()

    res = client.patch(
        f"/planwise/experiments/{e['id']}",
        params={"user_id": DEV_USER_ID},
        json={"status": "done", "reflection": "感觉还不错，没有想象中那么难。"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "done"
    assert body["reflection"] == "感觉还不错，没有想象中那么难。"


# ---------------------------------------------------------------------------
# Planwise suggestions
# ---------------------------------------------------------------------------


def test_suggest_experiments(client):
    d = _create_direction(client)
    res = client.post(
        "/planwise/suggest",
        json={"user_id": DEV_USER_ID, "direction_id": d["id"]},
    )
    assert res.status_code == 200
    suggestions = res.json()["suggestions"]
    assert len(suggestions) >= 1
    assert suggestions[0]["description"]


def test_suggest_direction_not_found(client):
    res = client.post(
        "/planwise/suggest",
        json={"user_id": DEV_USER_ID, "direction_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert res.status_code == 404


# ---------------------------------------------------------------------------
# Mood patterns
# ---------------------------------------------------------------------------


def _make_mood(client, score=3):
    return client.post(
        "/mood",
        json={
            "user_id": DEV_USER_ID,
            "mood_score": score,
            "anxiety_source": "future",
            "desired_support": "comfort",
            "note": "等待结果中",
        },
    )


def test_mood_patterns_too_few_entries(client):
    res = client.get("/mood/patterns", params={"user_id": DEV_USER_ID})
    assert res.status_code == 200
    body = res.json()
    assert body["has_pattern"] is False


def test_mood_patterns_with_enough_entries(client):
    for i in range(6):
        _make_mood(client, score=(i % 3) + 1)
    res = client.get("/mood/patterns", params={"user_id": DEV_USER_ID})
    assert res.status_code == 200
    body = res.json()
    assert body["has_pattern"] is True
    assert body["summary"]
    assert body["entry_count"] >= 6


# ---------------------------------------------------------------------------
# Memory delete
# ---------------------------------------------------------------------------


def test_delete_memory(client, memory_store):
    memory_store.upsert_memory(DEV_USER_ID, "test.key", "test value")
    memories = client.get("/memory", params={"user_id": DEV_USER_ID}).json()["memories"]
    target = next(m for m in memories if m["memory_key"] == "test.key")

    res = client.delete(f"/memory/{target['id']}", params={"user_id": DEV_USER_ID})
    assert res.status_code == 200
    assert res.json()["deleted"] is True


# ---------------------------------------------------------------------------
# Memory scoping — reflection.* filtered from Companion prompt
# ---------------------------------------------------------------------------


def test_reflection_memories_excluded_from_companion_prompt():
    from app.services.prompt_builder import memories_for_prompt

    memories = {
        "preferred_name": "老婆",
        "tone": "warm",
        "reflection.insight.123": "User may fear rejection.",
        "planwise.direction.abc": "Find sustainable work.",
        "daily.wake_time": "08:00",
    }
    result = memories_for_prompt(memories)
    assert "reflection.insight.123" not in result
    assert "planwise.direction.abc" not in result
    assert "daily.wake_time" in result
