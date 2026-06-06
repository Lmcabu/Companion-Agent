from abc import ABC, abstractmethod

from app.models import Memory, Message, MoodLog


class DataStore(ABC):
    @abstractmethod
    def ensure_user(self, user_id: str) -> None: ...

    @abstractmethod
    def list_messages(self, user_id: str) -> list[Message]: ...

    @abstractmethod
    def append_message(self, user_id: str, message: Message) -> Message: ...

    @abstractmethod
    def remove_last_message(self, user_id: str) -> None: ...

    @abstractmethod
    def list_memories(self, user_id: str, limit: int = 50) -> list[Memory]: ...

    @abstractmethod
    def add_memory(self, user_id: str, content: str) -> Memory: ...

    @abstractmethod
    def add_mood_log(self, user_id: str, level: str, note: str = "") -> MoodLog: ...

    @abstractmethod
    def list_mood_logs(self, user_id: str, limit: int = 20) -> list[MoodLog]: ...

    @abstractmethod
    def latest_mood(self, user_id: str) -> MoodLog | None: ...

    def get_history_for_openai(self, user_id: str) -> list[dict[str, str]]:
        rows = self.list_messages(user_id)
        return [{"role": message.role.value, "content": message.text} for message in rows]
