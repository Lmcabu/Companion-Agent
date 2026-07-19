from app.services.safety_mode import SafetyRetrievalMode, classify_safety_mode


def test_crisis_keywords_win():
    assert (
        classify_safety_mode("I might hurt myself tonight")
        == SafetyRetrievalMode.crisis
    )
    assert classify_safety_mode("我不想活了") == SafetyRetrievalMode.crisis


def test_abuse_keywords():
    assert (
        classify_safety_mode("My partner controls who I see and threatened me")
        == SafetyRetrievalMode.abuse
    )


def test_grounding_keywords():
    assert (
        classify_safety_mode("Can you guide a short breathing exercise?")
        == SafetyRetrievalMode.grounding
    )


def test_ordinary_default():
    assert classify_safety_mode("今天有点累") == SafetyRetrievalMode.ordinary
