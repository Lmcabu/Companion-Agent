from datetime import UTC, datetime
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    user = "user"
    assistant = "assistant"


class Message(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    role: MessageRole
    text: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Memory(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class MoodLog(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    level: str
    note: str = ""
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    user_message: Message
    assistant_message: Message


class MessagesResponse(BaseModel):
    messages: list[Message]


class MemoryCreateRequest(BaseModel):
    content: str


class MemoriesResponse(BaseModel):
    memories: list[Memory]


class MoodLogRequest(BaseModel):
    level: str
    note: str = ""


class MoodLogsResponse(BaseModel):
    mood_logs: list[MoodLog]
