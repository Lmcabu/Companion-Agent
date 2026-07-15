import json

from fastapi import APIRouter, Depends, HTTPException, Query

from app.config import get_settings
from app.deps import get_openai_service, get_supabase_service
from app.models.schemas import (
    CheckInGenerateRequest,
    CheckInGenerateResponse,
    PendingMessageItem,
    PendingMessagesResponse,
)
from app.services.openai_service import OpenAIService
from app.services.prompt_builder import build_system_prompt, resolve_preferred_name
from app.services.supabase_service import SupabaseService

router = APIRouter(tags=["check-in"])

BANNED = ("作为一个AI",)


@router.post("/check-in/generate", response_model=CheckInGenerateResponse)
def generate_checkin(
    body: CheckInGenerateRequest,
    store: SupabaseService = Depends(get_supabase_service),
    openai: OpenAIService = Depends(get_openai_service),
) -> CheckInGenerateResponse:
    memories = store.memories_as_map(body.user_id)
    system_prompt = build_system_prompt(
        mode="normal_mode",
        memories=memories,
        latest_mood=store.get_latest_mood(body.user_id),
    )
    try:
        message = openai.generate_checkin(
            system_prompt=system_prompt,
            time_of_day=body.time_of_day.value,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    max_len = get_settings().checkin_max_length
    if len(message) > max_len:
        message = message[: max_len - 1] + "…"
    for phrase in BANNED:
        if phrase in message:
            preferred = resolve_preferred_name(memories)
            message = f"{preferred}，我在呢。"
            break

    return CheckInGenerateResponse(message=message)


@router.get("/check-in/pending", response_model=PendingMessagesResponse)
def get_pending_checkins(
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> PendingMessagesResponse:
    """Return pending proactive messages, save them to history, mark as sent."""
    rows = store.get_pending_proactive_messages(user_id)
    if not rows:
        return PendingMessagesResponse(messages=[])

    items: list[PendingMessageItem] = []
    sent_ids: list[str] = []

    for row in rows:
        try:
            bubbles: list[str] = json.loads(row["content"])
        except (json.JSONDecodeError, KeyError):
            bubbles = [row.get("content", "")]

        # Persist each bubble to chat history at delivery time
        for bubble in bubbles:
            store.save_assistant_message(
                user_id=user_id, content=bubble, mode="normal_mode"
            )

        items.append(
            PendingMessageItem(
                id=str(row["id"]),
                trigger_type=row["trigger_type"],
                bubbles=bubbles,
            )
        )
        sent_ids.append(str(row["id"]))

    store.mark_proactive_messages_sent(sent_ids)
    return PendingMessagesResponse(messages=items)
