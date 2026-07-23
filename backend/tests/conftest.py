import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.deps import get_guide_retriever, get_openai_service, get_supabase_service
from app.main import app
from app.services.guide_retrieval import NullGuideRetriever
from app.services.openai_service import OpenAIService
from app.services.supabase_service import InMemorySupabaseService

DEV_USER_ID = "00000000-0000-4000-8000-000000000001"


@pytest.fixture(autouse=True)
def _disable_langsmith(monkeypatch):
    """Keep unit tests offline — never phone home to LangSmith."""
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "false")
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    monkeypatch.delenv("LANGCHAIN_API_KEY", raising=False)
    # configure_langsmith may have set these earlier in the process
    monkeypatch.setenv("LANGSMITH_TRACING", "false")


class MockOpenAIService(OpenAIService):
    def __init__(self) -> None:
        super().__init__(api_key="test-mock-key")

    def generate_reply_bubbles(
        self,
        *,
        user_message: str,
        mode: str,
        memories: dict[str, str],
        latest_mood: dict | None,
        recent_messages: list | None = None,
        guide_hits: list | None = None,
        safety_mode: str | None = None,
    ) -> list[str]:
        _ = (mode, memories, latest_mood, recent_messages, guide_hits, safety_mode)
        if "作为一个AI" in user_message:
            return ["bad"]
        return ["老婆，我在呢。", "今天先好好照顾自己。"]

    def generate_checkin(self, *, system_prompt: str, time_of_day: str) -> str:
        _ = system_prompt
        templates = {
            "morning": "老婆，早安。今天慢慢来就好。",
            "afternoon": "老婆，下午好。记得喝口水休息一下。",
            "night": "老婆，晚安。今天辛苦了，好好睡。",
        }
        return templates.get(time_of_day, "老婆，我在呢。")

    def structure_mood_entry(self, text: str, memories: dict) -> dict:
        _ = (text, memories)
        return {
            "possible_trigger": "mock trigger",
            "possible_need": "mock need",
            "thought_expressed": "mock thought",
            "observation": "mock observation",
        }

    def generate_planwise_suggestions(
        self, *, direction: str, confirmed_insights: list, memories: dict
    ) -> list:
        _ = (direction, confirmed_insights, memories)
        return [
            {"description": "先注意一下，当你想到这个方向时，心里是什么感觉。", "optional": True},
            {"description": "花五分钟写下一个可能的小步骤。", "optional": True},
            {"description": "现在什么都不做，只是留意。", "optional": True},
        ]

    def summarize_mood_patterns(self, entries: list, memories: dict) -> str | None:
        _ = (entries, memories)
        if len(entries) >= 5:
            return "最近几次记录中，焦虑情绪似乎在等待结果期间出现得较多。"
        return None

    def generate_reflection_turn(
        self, *, journey_type: str, messages: list, memories: dict
    ) -> dict:
        _ = (journey_type, memories)
        user_count = sum(1 for m in messages if m.get("role") == "user")
        if user_count >= 4:
            return {
                "question": None,
                "ready_for_hypothesis": True,
                "hypothesis": {
                    "statement": "A mock tentative belief.",
                    "evidence": ["User mentioned struggle."],
                    "counter_evidence": ["User also showed resilience."],
                    "alternative_explanations": ["Could be situational stress."],
                    "confidence": "medium",
                },
            }
        return {"question": "能说说更多吗？", "ready_for_hypothesis": False, "hypothesis": None}


@pytest.fixture
def memory_store() -> InMemorySupabaseService:
    store = InMemorySupabaseService()
    store.upsert_memory(DEV_USER_ID, "preferred_name", "老婆")
    store.upsert_memory(
        DEV_USER_ID, "tone", "stable boyfriend, warm, direct, lightly humorous"
    )
    return store


@pytest.fixture
def mock_openai() -> MockOpenAIService:
    return MockOpenAIService()


@pytest.fixture
def client(memory_store: InMemorySupabaseService, mock_openai: MockOpenAIService, monkeypatch):
    app.dependency_overrides[get_supabase_service] = lambda: memory_store
    app.dependency_overrides[get_openai_service] = lambda: mock_openai
    app.dependency_overrides[get_guide_retriever] = lambda: NullGuideRetriever()

    async def _fake_run_agent(**kwargs):
        _ = kwargs
        return ["老婆，我在呢。", "今天先好好照顾自己。"]

    async def _fake_run_agent_stream(**kwargs):
        _ = kwargs
        yield ("token", "老婆，我在呢。")
        yield ("end", '["老婆，我在呢。", "今天先好好照顾自己。"]')

    monkeypatch.setattr("app.routes.chat.run_agent", _fake_run_agent)
    monkeypatch.setattr("app.routes.chat.run_agent_stream", _fake_run_agent_stream)

    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def dev_user_id() -> str:
    return get_settings().dev_user_id
