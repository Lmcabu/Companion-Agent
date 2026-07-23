import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.deps import get_guide_retriever, get_openai_service, get_supabase_service
from app.models.schemas import ChatRequest, ChatResponse, RegenerateRequest, RegenerateResponse
from app.services.agent_service import _parse_bubbles, run_agent, run_agent_stream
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
async def post_chat(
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
    recent_feedback = store.get_recent_feedback(body.user_id, limit=20)

    settings = get_settings()
    guide_hits = guide.retrieve(text, mode=safety_mode, limit=settings.companion_guide_top_k)

    try:
        bubbles = await run_agent(
            user_message=text,
            mode=mode,
            memories=memories,
            latest_mood=latest_mood,
            recent_messages=recent_messages,
            guide_hits=_hits_for_prompt(guide_hits),
            safety_mode=safety_mode.value,
            preferred_language=body.language,
            recent_feedback=recent_feedback,
            store=store,
            user_id=body.user_id,
            openai_api_key=settings.openai_api_key,
            model=settings.agent_model,
            tavily_api_key=settings.tavily_api_key,
            run_name="chat",
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    last_row = store.save_chat_turn_bubbles(
        user_id=body.user_id,
        user_content=text,
        bubbles=bubbles,
        mode=mode,
    )
    bubble_ids = last_row.get("bubble_ids", [str(last_row["id"])])
    return ChatResponse(
        reply=" ".join(bubbles),
        bubbles=bubbles,
        bubble_ids=bubble_ids,
        mode=mode,
        message_id=str(last_row["id"]),
    )


@router.post("/chat/stream")
async def post_chat_stream(
    body: ChatRequest,
    store: SupabaseService = Depends(get_supabase_service),
    guide: GuideRetriever = Depends(get_guide_retriever),
) -> StreamingResponse:
    text = body.message.strip()
    if not text:
        raise HTTPException(status_code=400, detail="message cannot be empty")

    mode = detect_mode(text)
    safety_mode = classify_safety_mode(text)
    memories = store.memories_as_map(body.user_id)
    latest_mood = store.get_latest_mood(body.user_id)
    recent_messages = store.list_messages(body.user_id)
    recent_feedback = store.get_recent_feedback(body.user_id, limit=20)
    settings = get_settings()
    guide_hits = guide.retrieve(text, mode=safety_mode, limit=settings.companion_guide_top_k)

    async def generate():
        try:
            full_content = ""
            async for event_type, data in run_agent_stream(
                user_message=text,
                mode=mode,
                memories=memories,
                latest_mood=latest_mood,
                recent_messages=recent_messages,
                guide_hits=_hits_for_prompt(guide_hits),
                safety_mode=safety_mode.value,
                preferred_language=body.language,
                recent_feedback=recent_feedback,
                store=store,
                user_id=body.user_id,
                openai_api_key=settings.openai_api_key,
                model=settings.agent_model,
                tavily_api_key=settings.tavily_api_key,
                run_name="chat_stream",
            ):
                if event_type == "token":
                    payload = json.dumps({"type": "token", "delta": data}, ensure_ascii=False)
                    yield f"data: {payload}\n\n"
                elif event_type == "end":
                    full_content = data

            bubbles = _parse_bubbles(full_content)
            last_row = store.save_chat_turn_bubbles(
                user_id=body.user_id,
                user_content=text,
                bubbles=bubbles,
                mode=mode,
            )
            bubble_ids = last_row.get("bubble_ids", [str(last_row["id"])])
            done_payload = json.dumps(
                {
                    "type": "done",
                    "bubbles": bubbles,
                    "bubble_ids": bubble_ids,
                    "mode": mode,
                    "message_id": str(last_row["id"]),
                },
                ensure_ascii=False,
            )
            yield f"data: {done_payload}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'type': 'error', 'detail': str(exc)})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/chat/regenerate", response_model=RegenerateResponse)
async def post_regenerate(
    body: RegenerateRequest,
    store: SupabaseService = Depends(get_supabase_service),
    openai: OpenAIService = Depends(get_openai_service),
    guide: GuideRetriever = Depends(get_guide_retriever),
) -> RegenerateResponse:
    recent_messages = store.list_messages(body.user_id)
    user_msgs = [m for m in reversed(recent_messages) if m["role"] == "user"]
    if not user_msgs:
        raise HTTPException(status_code=404, detail="no user messages found")

    text = user_msgs[0]["content"]
    mode = detect_mode(text)
    safety_mode = classify_safety_mode(text)
    memories = store.memories_as_map(body.user_id)
    latest_mood = store.get_latest_mood(body.user_id)
    recent_feedback = store.get_recent_feedback(body.user_id, limit=20)

    settings = get_settings()
    guide_hits = guide.retrieve(text, mode=safety_mode, limit=settings.companion_guide_top_k)

    try:
        bubbles = await run_agent(
            user_message=text,
            mode=mode,
            memories=memories,
            latest_mood=latest_mood,
            recent_messages=recent_messages,
            guide_hits=_hits_for_prompt(guide_hits),
            safety_mode=safety_mode.value,
            preferred_language=body.language,
            recent_feedback=recent_feedback,
            store=store,
            user_id=body.user_id,
            openai_api_key=settings.openai_api_key,
            model=settings.agent_model,
            tavily_api_key=settings.tavily_api_key,
            run_name="chat_regenerate",
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    all_ids: list[str] = []
    last_row: dict = {}
    for bubble in bubbles:
        last_row = store.save_assistant_message(body.user_id, bubble, mode)
        all_ids.append(str(last_row["id"]))

    return RegenerateResponse(
        bubbles=bubbles,
        bubble_ids=all_ids,
        mode=mode,
        message_id=str(last_row["id"]) if last_row else "",
    )
