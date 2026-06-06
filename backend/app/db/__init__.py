from functools import lru_cache

from app.config import settings
from app.db.base import DataStore
from app.db.in_memory import InMemoryStore


@lru_cache
def get_store() -> DataStore:
    if settings.supabase_url and settings.supabase_service_role_key:
        from app.db.supabase_store import SupabaseStore

        return SupabaseStore(settings.supabase_url, settings.supabase_service_role_key)
    return InMemoryStore()
