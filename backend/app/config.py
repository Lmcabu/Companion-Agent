import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


class Settings:
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_service_role_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    dev_user_id: str = os.getenv(
        "DEV_USER_ID", "00000000-0000-4000-8000-000000000001"
    )
    checkin_max_length: int = 200
    chat_max_length: int = 400
    scheduler_tz: str = os.getenv("SCHEDULER_TZ", "America/New_York")


@lru_cache
def get_settings() -> Settings:
    return Settings()
