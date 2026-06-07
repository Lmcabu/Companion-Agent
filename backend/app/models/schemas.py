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


class ChatResponse(BaseModel):
    reply: str
    bubbles: list[str]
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
