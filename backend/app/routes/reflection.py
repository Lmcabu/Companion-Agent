"""Reflection Studio endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.deps import get_openai_service, get_supabase_service
from app.models.schemas import (
    ReflectionHypothesisRespondRequest,
    ReflectionHypothesisResponse,
    ReflectionInsightListResponse,
    ReflectionMessage,
    ReflectionMessageRequest,
    ReflectionSessionCreateRequest,
    ReflectionSessionResponse,
    ReflectionTurnResponse,
)
from app.services.openai_service import OpenAIService
from app.services.supabase_service import SupabaseService

router = APIRouter(prefix="/reflection", tags=["reflection"])

OPENING_QUESTIONS: dict[str, str] = {
    "limiting_belief": (
        "最近有没有一个时刻，你感到特别卡住、焦虑、羞愧，或者强烈想要证明自己？"
        "在那个时刻，你最害怕它会说明什么关于你的事情？"
    ),
    "patterns": (
        "回顾最近这几周或几个月，什么样的情境，最容易在你心里激起强烈或反复出现的感受？"
    ),
    "outside_view": (
        "如果有一个关心你的人，悄悄观察了你最近几天的生活，你觉得他们最会注意到什么？"
    ),
    "future_self": (
        "看看现在生活里的一些模式——如果这些都没有改变，你想象两三年后的自己，会是什么状态？"
    ),
    "avoided_question": (
        "当你静下来的时候，有没有一个关于自己或生活的问题，是你发现自己很快就会跳开不去想的？"
    ),
}


def _session_to_response(session: dict) -> ReflectionSessionResponse:
    msgs = [
        ReflectionMessage(
            role=m["role"],
            content=m["content"],
            created_at=m.get("created_at", ""),
        )
        for m in (session.get("messages") or [])
    ]
    hypotheses = [
        _hyp_to_response(h) for h in (session.get("hypotheses") or [])
    ]
    opening = next(
        (m.content for m in msgs if m.role == "assistant"), ""
    )
    return ReflectionSessionResponse(
        id=str(session["id"]),
        user_id=str(session["user_id"]),
        journey_type=session["journey_type"],
        status=session["status"],
        messages=msgs,
        hypotheses=hypotheses,
        opening_question=opening,
        created_at=session["created_at"],
    )


def _hyp_to_response(h: dict) -> ReflectionHypothesisResponse:
    def _coerce(val) -> list[str]:
        if isinstance(val, list):
            return val
        if isinstance(val, str):
            import json
            try:
                return json.loads(val)
            except Exception:
                return [val]
        return []

    return ReflectionHypothesisResponse(
        id=str(h["id"]),
        statement=h["statement"],
        evidence=_coerce(h.get("evidence", [])),
        counter_evidence=_coerce(h.get("counter_evidence", [])),
        alternative_explanations=_coerce(h.get("alternative_explanations", [])),
        confidence=h.get("confidence", "medium"),
        user_response=h.get("user_response", "not_reviewed"),
    )


@router.post("/sessions", response_model=ReflectionSessionResponse)
def create_session(
    body: ReflectionSessionCreateRequest,
    store: SupabaseService = Depends(get_supabase_service),
) -> ReflectionSessionResponse:
    session = store.create_reflection_session(body.user_id, body.journey_type.value)
    opening = OPENING_QUESTIONS[body.journey_type.value]
    store.append_reflection_message(session["id"], "assistant", opening)
    session = store.get_reflection_session(session["id"])
    return _session_to_response(session)


@router.get("/sessions/{session_id}", response_model=ReflectionSessionResponse)
def get_session(
    session_id: str,
    store: SupabaseService = Depends(get_supabase_service),
) -> ReflectionSessionResponse:
    session = store.get_reflection_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="session not found")
    return _session_to_response(session)


@router.post("/sessions/{session_id}/messages", response_model=ReflectionTurnResponse)
def send_message(
    session_id: str,
    body: ReflectionMessageRequest,
    store: SupabaseService = Depends(get_supabase_service),
    openai: OpenAIService = Depends(get_openai_service),
) -> ReflectionTurnResponse:
    session = store.get_reflection_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="session not found")
    if session["status"] not in ("active",):
        raise HTTPException(status_code=409, detail=f"session is {session['status']}")

    store.append_reflection_message(session_id, "user", body.content)
    session = store.get_reflection_session(session_id)

    memories = store.memories_as_map(body.user_id)
    result = openai.generate_reflection_turn(
        journey_type=session["journey_type"],
        messages=session.get("messages") or [],
        memories=memories,
    )

    if result.get("ready_for_hypothesis") and result.get("hypothesis"):
        raw_hyp = result["hypothesis"]
        hyp = store.add_reflection_hypothesis(
            session_id=session_id,
            user_id=body.user_id,
            statement=raw_hyp.get("statement", ""),
            evidence=raw_hyp.get("evidence", []),
            counter_evidence=raw_hyp.get("counter_evidence", []),
            alternative_explanations=raw_hyp.get("alternative_explanations", []),
            confidence=raw_hyp.get("confidence", "medium"),
        )
        store.update_reflection_session_status(session_id, "active")
        return ReflectionTurnResponse(
            hypothesis=_hyp_to_response(hyp),
            is_ready_for_hypothesis=True,
        )

    question = result.get("question") or "能说说更多吗？"
    store.append_reflection_message(session_id, "assistant", question)
    return ReflectionTurnResponse(question=question, is_ready_for_hypothesis=False)


@router.post("/sessions/{session_id}/pause", status_code=204)
def pause_session(
    session_id: str,
    store: SupabaseService = Depends(get_supabase_service),
) -> None:
    session = store.get_reflection_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="session not found")
    store.update_reflection_session_status(session_id, "paused")


@router.post("/sessions/{session_id}/stop", status_code=204)
def stop_session(
    session_id: str,
    store: SupabaseService = Depends(get_supabase_service),
) -> None:
    session = store.get_reflection_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="session not found")
    store.update_reflection_session_status(session_id, "stopped")


@router.post(
    "/sessions/{session_id}/hypotheses/{hypothesis_id}/confirm",
    response_model=ReflectionHypothesisResponse,
)
def confirm_hypothesis(
    session_id: str,
    hypothesis_id: str,
    body: ReflectionHypothesisRespondRequest,
    store: SupabaseService = Depends(get_supabase_service),
) -> ReflectionHypothesisResponse:
    hyp = store.update_hypothesis_response(hypothesis_id, "confirmed")
    if not hyp:
        raise HTTPException(status_code=404, detail="hypothesis not found")
    store.update_reflection_session_status(session_id, "completed")
    return _hyp_to_response(hyp)


@router.post(
    "/sessions/{session_id}/hypotheses/{hypothesis_id}/reject",
    response_model=ReflectionHypothesisResponse,
)
def reject_hypothesis(
    session_id: str,
    hypothesis_id: str,
    body: ReflectionHypothesisRespondRequest,
    store: SupabaseService = Depends(get_supabase_service),
) -> ReflectionHypothesisResponse:
    hyp = store.update_hypothesis_response(hypothesis_id, "rejected")
    if not hyp:
        raise HTTPException(status_code=404, detail="hypothesis not found")
    return _hyp_to_response(hyp)


@router.get("/insights", response_model=ReflectionInsightListResponse)
def list_insights(
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> ReflectionInsightListResponse:
    rows = store.list_confirmed_insights(user_id)
    return ReflectionInsightListResponse(insights=[_hyp_to_response(r) for r in rows])


@router.delete("/insights/{hypothesis_id}", status_code=204)
def delete_insight(
    hypothesis_id: str,
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> None:
    if not store.delete_insight(hypothesis_id, user_id):
        raise HTTPException(status_code=404, detail="insight not found")
