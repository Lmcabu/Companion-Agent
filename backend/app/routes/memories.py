from fastapi import APIRouter, Depends, HTTPException

from app.db import get_store
from app.deps import get_user_id
from app.models import MemoriesResponse, MemoryCreateRequest, Memory

router = APIRouter()


@router.get("/memories", response_model=MemoriesResponse)
def get_memories(user_id: str = Depends(get_user_id)) -> MemoriesResponse:
    store = get_store()
    store.ensure_user(user_id)
    return MemoriesResponse(memories=store.list_memories(user_id))


@router.post("/memories", response_model=Memory)
def post_memory(body: MemoryCreateRequest, user_id: str = Depends(get_user_id)) -> Memory:
    content = body.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="content cannot be empty")

    store = get_store()
    store.ensure_user(user_id)
    return store.add_memory(user_id, content)
