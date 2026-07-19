import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.deps import get_guide_retriever, get_openai_service, get_supabase_service
from app.main import app
from app.services.guide_retrieval import NullGuideRetriever
from app.services.openai_service import OpenAIService
from app.services.supabase_service import InMemorySupabaseService

DEV_USER_ID = "00000000-0000-4000-8000-000000000001"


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
def client(memory_store: InMemorySupabaseService, mock_openai: MockOpenAIService):
    app.dependency_overrides[get_supabase_service] = lambda: memory_store
    app.dependency_overrides[get_openai_service] = lambda: mock_openai
    app.dependency_overrides[get_guide_retriever] = lambda: NullGuideRetriever()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def dev_user_id() -> str:
    return get_settings().dev_user_id
