from app.services.mode_detector import detect_mode


def test_detect_anxious_mode():
    assert detect_mode("今天好焦虑，心慌") == "anxious_mode"


def test_detect_job_search_mode():
    assert detect_mode("明天有个面试，好紧张") == "job_search_mode"


def test_detect_sleep_mode():
    assert detect_mode("晚安老婆，哄我睡觉") == "sleep_mode"


def test_detect_coding_helper_mode():
    assert detect_mode("FastAPI 有个 bug 怎么办") == "coding_helper_mode"


def test_detect_normal_mode():
    assert detect_mode("今天天气不错") == "normal_mode"


def test_fallback_routes_to_coding_not_anxious():
    # "fallback" is a coding term and must not trigger anxious_mode
    assert (
        detect_mode("what's a good fallback for this API call?") == "coding_helper_mode"
    )
