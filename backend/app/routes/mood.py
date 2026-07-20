import logging
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query

from app.deps import get_openai_service, get_supabase_service
from app.models.schemas import (
    MoodCreateRequest,
    MoodHistoryResponse,
    MoodLogResponse,
    MoodPatternResponse,
    MoodStructureRequest,
    MoodStructureResponse,
    MoodUpdateRequest,
)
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


@router.get("/mood/history", response_model=MoodHistoryResponse)
def list_mood_history(
    user_id: str = Query(...),
    limit: int = Query(default=30, ge=1, le=100),
    store: SupabaseService = Depends(get_supabase_service),
) -> MoodHistoryResponse:
    rows = store.list_mood_logs(user_id, limit=limit)
    return MoodHistoryResponse(entries=[row_to_mood(r) for r in rows])


@router.patch("/mood/{log_id}", response_model=MoodLogResponse)
def update_mood(
    log_id: str,
    body: MoodUpdateRequest,
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> MoodLogResponse:
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="no fields to update")
    row = store.update_mood_log(log_id, user_id, updates)
    if row is None:
        raise HTTPException(status_code=404, detail="mood log not found")
    return row_to_mood(row)


@router.delete("/mood/{log_id}", status_code=204)
def delete_mood(
    log_id: str,
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> None:
    if not store.delete_mood_log(log_id, user_id):
        raise HTTPException(status_code=404, detail="mood log not found")


@router.get("/mood/patterns", response_model=MoodPatternResponse)
def get_mood_patterns(
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
    openai: OpenAIService = Depends(get_openai_service),
) -> MoodPatternResponse:
    rows = store.list_mood_logs(user_id, limit=30)
    if len(rows) < 5:
        return MoodPatternResponse(has_pattern=False, entry_count=len(rows))
    memories = store.memories_as_map(user_id)
    summary = openai.summarize_mood_patterns(rows, memories)
    return MoodPatternResponse(has_pattern=summary is not None, summary=summary, entry_count=len(rows))


@router.post("/mood/structure", response_model=MoodStructureResponse)
def structure_mood(
    body: MoodStructureRequest,
    store: SupabaseService = Depends(get_supabase_service),
    openai: OpenAIService = Depends(get_openai_service),
) -> MoodStructureResponse:
    if not body.text.strip():
        raise HTTPException(status_code=400, detail="text is required")
    memories = store.memories_as_map(body.user_id)
    raw = openai.structure_mood_entry(body.text, memories)
    from app.models.schemas import MoodAIStructure
    return MoodStructureResponse(ai_structure=MoodAIStructure(**{
        k: raw.get(k) for k in MoodAIStructure.model_fields
    }))
