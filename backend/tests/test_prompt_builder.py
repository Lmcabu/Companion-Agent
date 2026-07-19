from app.services.prompt_builder import (
    build_system_prompt,
    resolve_preferred_name,
    resolve_preferred_names,
)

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


# ── build_system_prompt — dynamic name ───────────────────────────────────────


def test_dynamic_name_prompt_when_enabled_and_multiple_names():
    prompt = build_system_prompt(
        mode="normal_mode",
        memories={
            "profile.preferred_names": "老婆, 宝宝",
            "agent.use_dynamic_name": "true",
        },
        latest_mood=None,
    )
    assert "vary naturally" in prompt
    assert "老婆" in prompt
    assert "宝宝" in prompt
    # Must NOT include the fixed "MUST call" instruction
    assert "MUST call" not in prompt


def test_fixed_name_prompt_when_dynamic_disabled():
    prompt = build_system_prompt(
        mode="normal_mode",
        memories={
            "profile.preferred_names": "老婆, 宝宝",
            "agent.use_dynamic_name": "false",
        },
        latest_mood=None,
    )
    assert "MUST call" in prompt
    assert "vary naturally" not in prompt


def test_fixed_name_prompt_when_only_one_name_even_if_dynamic_on():
    prompt = build_system_prompt(
        mode="normal_mode",
        memories={
            "profile.preferred_names": "老婆",
            "agent.use_dynamic_name": "true",
        },
        latest_mood=None,
    )
    # Only one name → fall back to fixed even if dynamic enabled
    assert "MUST call" in prompt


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
