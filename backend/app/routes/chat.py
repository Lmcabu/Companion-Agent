from fastapi import APIRouter, Depends, HTTPException

from app.config import get_settings
from app.deps import get_guide_retriever, get_openai_service, get_supabase_service
from app.models.schemas import ChatRequest, ChatResponse
from app.services.guide_retrieval import GuideHit, GuideRetriever
from app.services.mode_detector import detect_mode
from app.services.openai_service import OpenAIService
from app.services.safety_mode import classify_safety_mode
from app.services.supabase_service import SupabaseService

router = APIRouter(tags=["chat"])


def _hits_for_prompt(hits: list[GuideHit]) -> list[dict]:
    return [
        {
            "source_id": hit.source_id,
            "title": hit.title,
            "canonical_url": hit.canonical_url,
            "intended_use": hit.intended_use,
            "content": hit.content,
        }
        for hit in hits
    ]


@router.post("/chat", response_model=ChatResponse)
def post_chat(
    body: ChatRequest,
    store: SupabaseService = Depends(get_supabase_service),
    openai: OpenAIService = Depends(get_openai_service),
    guide: GuideRetriever = Depends(get_guide_retriever),
) -> ChatResponse:
    text = body.message.strip()
    if not text:
        raise HTTPException(status_code=400, detail="message cannot be empty")

    mode = detect_mode(text)
    safety_mode = classify_safety_mode(text)
    memories = store.memories_as_map(body.user_id)
    latest_mood = store.get_latest_mood(body.user_id)
    recent_messages = store.list_messages(body.user_id)

    settings = get_settings()
    guide_hits = guide.retrieve(
        text,
        mode=safety_mode,
        limit=settings.companion_guide_top_k,
    )

    try:
        bubbles = openai.generate_reply_bubbles(
            user_message=text,
            mode=mode,
            memories=memories,
            latest_mood=latest_mood,
            recent_messages=recent_messages,
            guide_hits=_hits_for_prompt(guide_hits),
            safety_mode=safety_mode.value,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    last_row = store.save_chat_turn_bubbles(
        user_id=body.user_id,
        user_content=text,
        bubbles=bubbles,
        mode=mode,
    )

    return ChatResponse(
        reply=" ".join(bubbles),
        bubbles=bubbles,
        mode=mode,
        message_id=str(last_row["id"]),
    )
