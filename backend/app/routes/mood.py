import logging
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query

from app.deps import get_openai_service, get_supabase_service
from app.models.schemas import MoodCreateRequest, MoodLogResponse
from app.services.openai_service import OpenAIService
from app.services.supabase_service import SupabaseService, row_to_mood

log = logging.getLogger(__name__)
router = APIRouter(tags=["mood"])

LOW_MOOD_THRESHOLD = 2
FOLLOWUP_DELAY_HOURS = 2.5


@router.post("/mood", response_model=MoodLogResponse)
def create_mood(
    body: MoodCreateRequest,
    store: SupabaseService = Depends(get_supabase_service),
    openai: OpenAIService = Depends(get_openai_service),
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

    # Schedule a gentle follow-up for low mood scores
    if body.mood_score <= LOW_MOOD_THRESHOLD and not store.has_pending_mood_followup(
        body.user_id
    ):
        context = {"mood_score": body.mood_score, "note": body.note or ""}
        followup_time = datetime.now(UTC) + timedelta(hours=FOLLOWUP_DELAY_HOURS)
        try:
            memories = store.memories_as_map(body.user_id)
            latest_mood = store.get_latest_mood(body.user_id)
            bubbles = openai.generate_proactive_bubbles(
                trigger_type="mood_followup",
                context=context,
                memories=memories,
                latest_mood=latest_mood,
            )
            store.schedule_proactive_message(
                user_id=body.user_id,
                scheduled_for=followup_time,
                trigger_type="mood_followup",
                bubbles=bubbles,
                context=context,
            )
        except Exception:
            log.exception("mood follow-up scheduling failed user=%s", body.user_id)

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
