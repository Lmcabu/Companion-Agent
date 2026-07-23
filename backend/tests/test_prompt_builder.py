from app.services.prompt_builder import (
    build_system_prompt,
    detect_reply_language,
    resolve_address_pool,
    resolve_preferred_name,
    resolve_preferred_names,
)

def test_address_pool_expands_chinese_primary():
    pool, locked = resolve_address_pool({"preferred_name": "老婆"})
    assert locked is False
    assert pool[0] == "老婆"
    assert "宝宝" in pool
    assert "宝贝" in pool


def test_address_pool_locks_when_disabled():
    pool, locked = resolve_address_pool(
        {"preferred_name": "老婆", "agent.use_dynamic_name": "false"}
    )
    assert locked is True
    assert pool == ["老婆"]


# ── resolve_preferred_names ──────────────────────────────────────────────────


def test_preferred_names_from_profile_preferred_names():
    names = resolve_preferred_names({"profile.preferred_names": "老婆, 宝宝, Daisy"})
    assert names == ["老婆", "宝宝", "Daisy"]


def test_preferred_names_falls_back_to_preferred_address():
    names = resolve_preferred_names({"profile.preferred_address": "小明"})
    assert names == ["小明"]


def test_preferred_names_falls_back_to_legacy_preferred_name():
    names = resolve_preferred_names({"preferred_name": "老婆"})
    assert names == ["老婆"]


def test_preferred_names_default_when_empty():
    names = resolve_preferred_names({})
    assert names == ["老婆"]


def test_preferred_name_returns_first():
    assert resolve_preferred_name({"profile.preferred_names": "宝宝, 老婆"}) == "宝宝"


def test_profile_preferred_names_takes_priority_over_address():
    names = resolve_preferred_names(
        {
            "profile.preferred_names": "Daisy, 宝贝",
            "profile.preferred_address": "老婆",
            "preferred_name": "baby",
        }
    )
    assert names == ["Daisy", "宝贝"]


# ── build_system_prompt — nicknames ──────────────────────────────────────────


def test_nicknames_rotate_by_default_from_primary():
    prompt = build_system_prompt(
        mode="normal_mode",
        memories={"preferred_name": "老婆"},
        latest_mood=None,
    )
    assert "rotate sweetly" in prompt
    assert "宝宝" in prompt
    assert "宝贝" in prompt
    assert "MUST call" not in prompt


def test_explicit_preferred_names_list_is_used():
    prompt = build_system_prompt(
        mode="normal_mode",
        memories={
            "profile.preferred_names": "老婆, 宝宝, Daisy",
        },
        latest_mood=None,
    )
    assert "老婆, 宝宝, Daisy" in prompt or "老婆,宝宝,Daisy" in prompt.replace(" ", "")
    assert "rotate sweetly" in prompt
    assert "MUST call" not in prompt


def test_locked_name_when_dynamic_disabled():
    prompt = build_system_prompt(
        mode="normal_mode",
        memories={
            "profile.preferred_names": "老婆, 宝宝",
            "agent.use_dynamic_name": "false",
        },
        latest_mood=None,
    )
    assert "preferred_name: 老婆" in prompt
    assert "rotate sweetly" not in prompt


# ── build_system_prompt — profile keys injected ──────────────────────────────


def test_response_length_injected_in_prompt():
    prompt = build_system_prompt(
        mode="normal_mode",
        memories={
            "preferred_name": "老婆",
            "agent.response_length_default": "简短 2-3 句",
        },
        latest_mood=None,
    )
    assert "简短 2-3 句" in prompt


def test_emotional_need_injected_in_prompt():
    prompt = build_system_prompt(
        mode="anxious_mode",
        memories={
            "preferred_name": "老婆",
            "emotional_support.primary_need": "先听我说完",
        },
        latest_mood=None,
    )
    assert "先听我说完" in prompt


def test_coding_style_only_in_coding_mode():
    memories = {"preferred_name": "老婆", "coding.default_teaching_style": "先给答案"}
    prompt_coding = build_system_prompt(
        mode="coding_helper_mode", memories=memories, latest_mood=None
    )
    prompt_normal = build_system_prompt(
        mode="normal_mode", memories=memories, latest_mood=None
    )
    # The labeled instruction should only appear in coding mode
    assert "Coding teaching style: 先给答案" in prompt_coding
    assert "Coding teaching style: 先给答案" not in prompt_normal


def test_guide_hits_injected_with_crisis_safety_mode():
    prompt = build_system_prompt(
        mode="anxious_mode",
        memories={"preferred_name": "老婆"},
        latest_mood=None,
        safety_mode="crisis",
        guide_hits=[
            {
                "title": "988 Lifeline",
                "source_id": "samhsa_988",
                "canonical_url": "https://988lifeline.org/",
                "intended_use": "crisis_reference",
                "content": "If you need emotional support, reach out to 988.",
            }
        ],
    )
    assert "companion_guide_evidence" in prompt
    assert "safety_mode: crisis" in prompt
    assert "samhsa_988" in prompt
    assert (
        "do not romanticize" in prompt.lower() or "Prioritize real-world help" in prompt
    )


# ── reply language ───────────────────────────────────────────────────────────


def test_detect_reply_language_english_with_chinese_nickname():
    assert detect_reply_language("Why you speak in Chinese") == "en"
    assert detect_reply_language("Just busy with interviews") == "en"
    assert detect_reply_language("Do you love me 老婆") == "en"


def test_detect_reply_language_chinese():
    assert detect_reply_language("你为什么说中文") == "zh"
    assert detect_reply_language("今天好累") == "zh"


def test_english_user_message_forces_english_reply_constraint():
    prompt = build_system_prompt(
        mode="normal_mode",
        memories={"preferred_name": "老婆"},
        latest_mood=None,
        user_message="Why you speak in Chinese",
        recent_messages=[
            {"role": "assistant", "content": "对不起，老婆。我会多给你发消息的！"}
        ],
    )
    assert "REQUIRED_REPLY_LANGUAGE: English" in prompt
    assert "Nickname language does not change reply language" in prompt


def test_chinese_user_message_forces_chinese_reply_constraint():
    prompt = build_system_prompt(
        mode="normal_mode",
        memories={"preferred_name": "老婆"},
        latest_mood=None,
        user_message="今天好累",
    )
    assert "REQUIRED_REPLY_LANGUAGE: Chinese" in prompt


def test_companion_is_person_not_interviewer():
    prompt = build_system_prompt(
        mode="normal_mode",
        memories={
            "preferred_name": "老婆",
            "agent.boyfriend_companion_style": "warm presence, not counselor",
        },
        latest_mood=None,
        user_message="you just ask questions",
    )
    assert "parallel dimension" in prompt
    assert "Do not end most turns with a question" in prompt
    assert "Companion presence: warm presence, not counselor" in prompt
    assert "Want to talk about it?" in prompt  # listed as a banned template
