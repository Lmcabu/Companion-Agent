import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response

from app.deps import get_supabase_service
from app.models.schemas import FeedbackRequest, FeedbackResponse
from app.services.supabase_service import SupabaseService

router = APIRouter(tags=["feedback"])

_VALID_RATINGS = {-1, 1}
_VALID_TRIGGERS = {"thumbs", "regenerate", "correction"}


@router.post("/feedback", response_model=FeedbackResponse)
def post_feedback(
    body: FeedbackRequest,
    store: SupabaseService = Depends(get_supabase_service),
) -> FeedbackResponse:
    if body.rating not in _VALID_RATINGS:
        raise HTTPException(status_code=400, detail="rating must be 1 or -1")
    if body.trigger not in _VALID_TRIGGERS:
        raise HTTPException(status_code=400, detail=f"trigger must be one of {_VALID_TRIGGERS}")

    row = store.save_feedback(
        user_id=body.user_id,
        message_id=body.message_id,
        rating=body.rating,
        message_content=body.message_content,
        correction=body.correction,
        trigger=body.trigger,
    )
    return FeedbackResponse(id=str(row["id"]))


@router.get("/feedback/export")
def export_feedback(
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> Response:
    """Export feedback as JSONL — suitable for review and OpenAI fine-tuning prep."""
    feedback = store.get_recent_feedback(user_id, limit=2000)
    pairs = []
    for f in feedback:
        content = f.get("message_content") or ""
        correction = f.get("correction") or ""
        rating = f.get("rating")
        if not content and not correction:
            continue
        entry: dict = {
            "rating": rating,
            "assistant_response": content,
            "trigger": f.get("trigger"),
            "created_at": str(f.get("created_at", "")),
        }
        if correction:
            entry["preferred_response"] = correction
        pairs.append(entry)

    lines = [json.dumps(p, ensure_ascii=False) for p in pairs]
    return Response(
        content="\n".join(lines),
        media_type="application/x-ndjson",
        headers={"Content-Disposition": f'attachment; filename="feedback_{user_id[:8]}.jsonl"'},
    )
