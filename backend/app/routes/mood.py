from fastapi import APIRouter, Depends, HTTPException, Query

from app.deps import get_supabase_service
from app.models.schemas import MoodCreateRequest, MoodLogResponse
from app.services.supabase_service import SupabaseService, row_to_mood

router = APIRouter(tags=["mood"])


@router.post("/mood", response_model=MoodLogResponse)
def create_mood(
    body: MoodCreateRequest,
    store: SupabaseService = Depends(get_supabase_service),
) -> MoodLogResponse:
    row = store.create_mood_log(
        {
            "user_id": body.user_id,
            "mood_score": body.mood_score,
            "anxiety_source": body.anxiety_source.value,
            "desired_support": body.desired_support.value,
            "note": body.note,
        }
    )
    return row_to_mood(row)


@router.get("/mood/latest", response_model=MoodLogResponse)
def get_latest_mood(
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> MoodLogResponse:
    row = store.get_latest_mood(user_id)
    if row is None:
        raise HTTPException(status_code=404, detail="no mood logs found")
    return row_to_mood(row)
