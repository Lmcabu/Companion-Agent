from fastapi import APIRouter, Depends, Query

from app.deps import get_supabase_service
from app.models.schemas import MessageItemResponse, MessageListResponse
from app.services.supabase_service import SupabaseService

router = APIRouter(tags=["messages"])


@router.get("/messages", response_model=MessageListResponse)
def list_messages(
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> MessageListResponse:
    rows = store.list_messages(user_id)
    return MessageListResponse(
        messages=[
            MessageItemResponse(
                id=row["id"],
                user_id=row["user_id"],
                role=row["role"],
                content=row["content"],
                mode=row.get("mode"),
                created_at=row["created_at"],
            )
            for row in rows
        ]
    )
