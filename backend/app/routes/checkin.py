from fastapi import APIRouter, Depends, HTTPException

from app.config import get_settings
from app.deps import get_openai_service, get_supabase_service
from app.models.schemas import CheckInGenerateRequest, CheckInGenerateResponse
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
