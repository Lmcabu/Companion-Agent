import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_service_role_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    dev_user_id: str = os.getenv("DEV_USER_ID", "00000000-0000-4000-8000-000000000001")
    checkin_max_length: int = 200
    chat_max_length: int = 400
    scheduler_tz: str = os.getenv("SCHEDULER_TZ", "America/New_York")
    # Companion Guide RAG (off by default until pgvector is populated)
    companion_guide_rag_enabled: bool = _env_bool("COMPANION_GUIDE_RAG_ENABLED", False)
    companion_guide_embedding_model: str = os.getenv(
        "COMPANION_GUIDE_EMBEDDING_MODEL", "text-embedding-3-small"
    )
    companion_guide_embedding_dimensions: int = int(
        os.getenv("COMPANION_GUIDE_EMBEDDING_DIMENSIONS", "1536")
    )
    companion_guide_similarity_threshold: float = float(
        os.getenv("COMPANION_GUIDE_SIMILARITY_THRESHOLD", "0.2")
    )
    companion_guide_top_k: int = int(os.getenv("COMPANION_GUIDE_TOP_K", "3"))
    # Agent tools
    tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")
    agent_model: str = os.getenv("AGENT_MODEL", "gpt-4o-mini")
    # LangSmith (optional — agent tracing)
    langsmith_tracing: bool = _env_bool("LANGSMITH_TRACING", False)
    langsmith_api_key: str = os.getenv("LANGSMITH_API_KEY", "") or os.getenv(
        "LANGCHAIN_API_KEY", ""
    )
    langsmith_project: str = os.getenv("LANGSMITH_PROJECT", "") or os.getenv(
        "LANGCHAIN_PROJECT", "bellis-companion"
    )
    langsmith_endpoint: str = os.getenv("LANGSMITH_ENDPOINT", "") or os.getenv(
        "LANGCHAIN_ENDPOINT", ""
    )
    # Auth
    jwt_secret: str = os.getenv("JWT_SECRET", "")
    apple_bundle_id: str = os.getenv("APPLE_BUNDLE_ID", "com.companionagent.app")


@lru_cache
def get_settings() -> Settings:
    return Settings()
