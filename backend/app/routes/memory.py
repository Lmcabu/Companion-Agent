from fastapi import APIRouter, Depends, Query

from app.deps import get_supabase_service
from app.models.schemas import (
    MemoryCreateRequest,
    MemoryDeleteResponse,
    MemoryListResponse,
    MemoryResponse,
)
from app.services.supabase_service import SupabaseService, row_to_memory

router = APIRouter(tags=["memory"])


@router.post("/memory", response_model=MemoryResponse)
def create_memory(
    body: MemoryCreateRequest,
    store: SupabaseService = Depends(get_supabase_service),
) -> MemoryResponse:
    row = store.upsert_memory(body.user_id, body.memory_key, body.memory_value)
    return row_to_memory(row)


@router.get("/memory", response_model=MemoryListResponse)
def list_memories(
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> MemoryListResponse:
    rows = store.list_memories(user_id)
    return MemoryListResponse(memories=[row_to_memory(r) for r in rows])


@router.delete("/memory/{memory_id}", response_model=MemoryDeleteResponse)
def delete_memory(
    memory_id: str,
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> MemoryDeleteResponse:
    deleted = store.delete_memory(memory_id, user_id)
    return MemoryDeleteResponse(deleted=deleted)
