"""Planwise — gentle life navigation endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.deps import get_openai_service, get_supabase_service
from app.models.schemas import (
    PlanwiseDirectionCreateRequest,
    PlanwiseDirectionListResponse,
    PlanwiseDirectionResponse,
    PlanwiseDirectionUpdateRequest,
    PlanwiseExperimentCreateRequest,
    PlanwiseExperimentResponse,
    PlanwiseExperimentUpdateRequest,
    PlanwiseSuggestRequest,
    PlanwiseSuggestResponse,
    PlanwiseSuggestion,
)
from app.services.openai_service import OpenAIService
from app.services.supabase_service import SupabaseService

router = APIRouter(prefix="/planwise", tags=["planwise"])


def _dir_row(row: dict) -> PlanwiseDirectionResponse:
    return PlanwiseDirectionResponse(
        id=str(row["id"]),
        user_id=str(row["user_id"]),
        direction=row["direction"],
        user_defined_meaning=row.get("user_defined_meaning"),
        status=row["status"],
        created_at=row["created_at"],
    )


def _exp_row(row: dict) -> PlanwiseExperimentResponse:
    return PlanwiseExperimentResponse(
        id=str(row["id"]),
        direction_id=str(row["direction_id"]),
        user_id=str(row["user_id"]),
        description=row["description"],
        optional=row.get("optional", True),
        status=row["status"],
        reflection=row.get("reflection"),
        created_at=row["created_at"],
    )


# ---------------------------------------------------------------------------
# Directions
# ---------------------------------------------------------------------------


@router.post("/directions", response_model=PlanwiseDirectionResponse)
def create_direction(
    body: PlanwiseDirectionCreateRequest,
    store: SupabaseService = Depends(get_supabase_service),
) -> PlanwiseDirectionResponse:
    row = store.create_planwise_direction(
        body.user_id, body.direction, body.user_defined_meaning
    )
    return _dir_row(row)


@router.get("/directions", response_model=PlanwiseDirectionListResponse)
def list_directions(
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> PlanwiseDirectionListResponse:
    rows = store.list_planwise_directions(user_id)
    return PlanwiseDirectionListResponse(directions=[_dir_row(r) for r in rows])


@router.patch("/directions/{direction_id}", response_model=PlanwiseDirectionResponse)
def update_direction(
    direction_id: str,
    body: PlanwiseDirectionUpdateRequest,
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> PlanwiseDirectionResponse:
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="no fields to update")
    row = store.update_planwise_direction(direction_id, user_id, updates)
    if not row:
        raise HTTPException(status_code=404, detail="direction not found")
    return _dir_row(row)


@router.delete("/directions/{direction_id}", status_code=204)
def delete_direction(
    direction_id: str,
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> None:
    if not store.delete_planwise_direction(direction_id, user_id):
        raise HTTPException(status_code=404, detail="direction not found")


# ---------------------------------------------------------------------------
# Experiments
# ---------------------------------------------------------------------------


@router.post(
    "/directions/{direction_id}/experiments",
    response_model=PlanwiseExperimentResponse,
)
def create_experiment(
    direction_id: str,
    body: PlanwiseExperimentCreateRequest,
    store: SupabaseService = Depends(get_supabase_service),
) -> PlanwiseExperimentResponse:
    row = store.create_planwise_experiment(
        direction_id, body.user_id, body.description, body.optional
    )
    return _exp_row(row)


@router.get(
    "/directions/{direction_id}/experiments",
    response_model=list[PlanwiseExperimentResponse],
)
def list_experiments(
    direction_id: str,
    store: SupabaseService = Depends(get_supabase_service),
) -> list[PlanwiseExperimentResponse]:
    return [_exp_row(r) for r in store.list_planwise_experiments(direction_id)]


@router.patch("/experiments/{experiment_id}", response_model=PlanwiseExperimentResponse)
def update_experiment(
    experiment_id: str,
    body: PlanwiseExperimentUpdateRequest,
    user_id: str = Query(...),
    store: SupabaseService = Depends(get_supabase_service),
) -> PlanwiseExperimentResponse:
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="no fields to update")
    row = store.update_planwise_experiment(experiment_id, user_id, updates)
    if not row:
        raise HTTPException(status_code=404, detail="experiment not found")
    return _exp_row(row)


# ---------------------------------------------------------------------------
# AI suggestions
# ---------------------------------------------------------------------------


@router.post("/suggest", response_model=PlanwiseSuggestResponse)
def suggest_experiments(
    body: PlanwiseSuggestRequest,
    store: SupabaseService = Depends(get_supabase_service),
    openai: OpenAIService = Depends(get_openai_service),
) -> PlanwiseSuggestResponse:
    directions = store.list_planwise_directions(body.user_id)
    direction_row = next((d for d in directions if str(d["id"]) == body.direction_id), None)
    if not direction_row:
        raise HTTPException(status_code=404, detail="direction not found")

    confirmed = store.list_confirmed_insights(body.user_id)
    insight_texts = [h["statement"] for h in confirmed[:3]]
    memories = store.memories_as_map(body.user_id)

    raw = openai.generate_planwise_suggestions(
        direction=direction_row["direction"],
        confirmed_insights=insight_texts,
        memories=memories,
    )
    suggestions = [
        PlanwiseSuggestion(description=item.get("description", ""), optional=item.get("optional", True))
        for item in raw
        if item.get("description")
    ]
    return PlanwiseSuggestResponse(suggestions=suggestions)
