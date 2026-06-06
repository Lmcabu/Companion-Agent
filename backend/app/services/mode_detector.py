"""Conversation mode detection — see docs/AGENT_BEHAVIOR_SPEC.md."""

_ANXIOUS = ("焦虑", "难受", "fallback", "不回消息", "心慌", "好累")
_JOB = ("面试", "recruiter", "resume", "offer", "salary", "工作", "投递")
_SLEEP = ("睡觉", "困", "晚安", "哄睡")
_CODING = ("code", "bug", "fastapi", "swift", "xcode", "supabase", "api")


def _contains(message: str, text: str, keyword: str) -> bool:
    if keyword.isascii():
        return keyword.casefold() in text
    return keyword in message


def _matches_any(message: str, text: str, keywords: tuple[str, ...]) -> bool:
    return any(_contains(message, text, k) for k in keywords)


def detect_mode(message: str) -> str:
    text = message.casefold()
    if _matches_any(message, text, _ANXIOUS):
        return "anxious_mode"
    if _matches_any(message, text, _JOB):
        return "job_search_mode"
    if _matches_any(message, text, _SLEEP):
        return "sleep_mode"
    if _matches_any(message, text, _CODING):
        return "coding_helper_mode"
    return "normal_mode"
