from fastapi import APIRouter, Depends, HTTPException

from app.deps import get_openai_service, get_supabase_service
from app.models.schemas import ChatRequest, ChatResponse
from app.services.mode_detector import detect_mode
from app.services.openai_service import OpenAIService
from app.services.supabase_service import SupabaseService

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def post_chat(
    body: ChatRequest,
    store: SupabaseService = Depends(get_supabase_service),
    openai: OpenAIService = Depends(get_openai_service),
) -> ChatResponse:
    text = body.message.strip()
    if not text:
        raise HTTPException(status_code=400, detail="message cannot be empty")

    mode = detect_mode(text)
    memories = store.memories_as_map(body.user_id)
    latest_mood = store.get_latest_mood(body.user_id)
    recent_messages = store.list_messages(body.user_id)

    try:
        reply = openai.generate_reply(
            user_message=text,
            mode=mode,
            memories=memories,
            latest_mood=latest_mood,
            recent_messages=recent_messages,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    assistant_row = store.save_chat_turn(
        user_id=body.user_id,
        user_content=text,
        assistant_content=reply,
        mode=mode,
    )

    return ChatResponse(
        reply=reply,
        mode=mode,
        message_id=str(assistant_row["id"]),
    )
