from datetime import datetime
from enum import Enum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class AnxietySource(str, Enum):
    work = "work"
    relationship = "relationship"
    future = "future"
    body = "body"
    other = "other"


class DesiredSupport(str, Enum):
    comfort = "comfort"
    analysis = "analysis"
    sleep = "sleep"
    action = "action"


class TimeOfDay(str, Enum):
    morning = "morning"
    afternoon = "afternoon"
    night = "night"


ConversationMode = Literal[
    "normal_mode",
    "anxious_mode",
    "job_search_mode",
    "sleep_mode",
    "coding_helper_mode",
]


class HealthResponse(BaseModel):
    status: str
    store: str | None = None
    store_type: str | None = None


class ChatRequest(BaseModel):
    user_id: str
    message: str
    language: str | None = None  # "en" | "zh" — sent from the iOS language picker


class ChatResponse(BaseModel):
    reply: str
    bubbles: list[str]
    bubble_ids: list[str]
    mode: str
    message_id: str


class FeedbackRequest(BaseModel):
    user_id: str
    message_id: str
    message_content: str | None = None
    rating: int  # +1 like | -1 dislike
    correction: str | None = None
    trigger: str = "thumbs"  # "thumbs" | "regenerate" | "correction"


class FeedbackResponse(BaseModel):
    id: str


class RegenerateRequest(BaseModel):
    user_id: str
    language: str | None = None


class RegenerateResponse(BaseModel):
    bubbles: list[str]
    bubble_ids: list[str]
    mode: str
    message_id: str


class MessageItemResponse(BaseModel):
    id: UUID
    user_id: UUID
    role: str
    content: str
    mode: str | None = None
    created_at: datetime


class MessageListResponse(BaseModel):
    messages: list[MessageItemResponse]


class MoodCreateRequest(BaseModel):
    user_id: str
    mood_score: int = Field(ge=1, le=5)
    anxiety_source: AnxietySource
    desired_support: DesiredSupport
    note: str | None = None


class MoodLogResponse(BaseModel):
    id: UUID
    user_id: UUID
    mood_score: int
    anxiety_source: str
    desired_support: str
    note: str | None
    created_at: datetime


class MemoryCreateRequest(BaseModel):
    user_id: str
    memory_key: str
    memory_value: str


class MemoryResponse(BaseModel):
    id: UUID
    user_id: UUID
    memory_key: str
    memory_value: str
    created_at: datetime
    updated_at: datetime


class MemoryListResponse(BaseModel):
    memories: list[MemoryResponse]


class CheckInGenerateRequest(BaseModel):
    user_id: str
    time_of_day: TimeOfDay


class CheckInGenerateResponse(BaseModel):
    message: str


class PendingMessageItem(BaseModel):
    id: str
    trigger_type: str
    bubbles: list[str]


class PendingMessagesResponse(BaseModel):
    messages: list[PendingMessageItem]


# ---------------------------------------------------------------------------
# Mood Journal — extended
# ---------------------------------------------------------------------------

class MoodHistoryResponse(BaseModel):
    entries: list[MoodLogResponse]


class MoodUpdateRequest(BaseModel):
    ai_structure_accepted: bool | None = None
    note: str | None = None


class MoodStructureRequest(BaseModel):
    user_id: str
    text: str


class MoodAIStructure(BaseModel):
    possible_trigger: str | None = None
    possible_need: str | None = None
    thought_expressed: str | None = None
    observation: str | None = None


class MoodStructureResponse(BaseModel):
    ai_structure: MoodAIStructure


# ---------------------------------------------------------------------------
# Reflection Studio
# ---------------------------------------------------------------------------

class ReflectionJourneyType(str, Enum):
    limiting_belief = "limiting_belief"
    patterns = "patterns"
    outside_view = "outside_view"
    future_self = "future_self"
    avoided_question = "avoided_question"


class ReflectionSessionCreateRequest(BaseModel):
    user_id: str
    journey_type: ReflectionJourneyType


class ReflectionMessage(BaseModel):
    role: str
    content: str
    created_at: datetime


class ReflectionHypothesisResponse(BaseModel):
    id: str
    statement: str
    evidence: list[str]
    counter_evidence: list[str]
    alternative_explanations: list[str]
    confidence: str
    user_response: str


class ReflectionSessionResponse(BaseModel):
    id: str
    user_id: str
    journey_type: str
    status: str
    messages: list[ReflectionMessage]
    hypotheses: list[ReflectionHypothesisResponse]
    opening_question: str
    created_at: datetime


class ReflectionMessageRequest(BaseModel):
    user_id: str
    content: str


class ReflectionTurnResponse(BaseModel):
    question: str | None = None
    hypothesis: ReflectionHypothesisResponse | None = None
    is_ready_for_hypothesis: bool = False


class ReflectionInsightListResponse(BaseModel):
    insights: list[ReflectionHypothesisResponse]


class ReflectionHypothesisRespondRequest(BaseModel):
    user_id: str


# ---------------------------------------------------------------------------
# Planwise
# ---------------------------------------------------------------------------

class PlanwiseDirectionCreateRequest(BaseModel):
    user_id: str
    direction: str
    user_defined_meaning: str | None = None


class PlanwiseDirectionResponse(BaseModel):
    id: str
    user_id: str
    direction: str
    user_defined_meaning: str | None
    status: str
    created_at: datetime


class PlanwiseDirectionListResponse(BaseModel):
    directions: list[PlanwiseDirectionResponse]


class PlanwiseDirectionUpdateRequest(BaseModel):
    direction: str | None = None
    user_defined_meaning: str | None = None
    status: str | None = None


class PlanwiseExperimentCreateRequest(BaseModel):
    user_id: str
    description: str
    optional: bool = True


class PlanwiseExperimentResponse(BaseModel):
    id: str
    direction_id: str
    user_id: str
    description: str
    optional: bool
    status: str
    reflection: str | None
    created_at: datetime


class PlanwiseExperimentUpdateRequest(BaseModel):
    status: str | None = None
    reflection: str | None = None


class PlanwiseSuggestRequest(BaseModel):
    user_id: str
    direction_id: str


class PlanwiseSuggestion(BaseModel):
    description: str
    optional: bool = True


class PlanwiseSuggestResponse(BaseModel):
    suggestions: list[PlanwiseSuggestion]


# ---------------------------------------------------------------------------
# Mood patterns
# ---------------------------------------------------------------------------

class MoodPatternResponse(BaseModel):
    has_pattern: bool
    summary: str | None = None
    entry_count: int


# ---------------------------------------------------------------------------
# Memory management
# ---------------------------------------------------------------------------

class MemoryDeleteResponse(BaseModel):
    deleted: bool
