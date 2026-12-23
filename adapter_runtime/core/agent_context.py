import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from communication.message_schema import AgentMessage


class AgentContext(BaseModel):
    """Shared conversation context tracked across heterogeneous agent interactions."""

    conversation_id: str
    participants: list[str] = Field(default_factory=list)
    history: list[AgentMessage] = Field(default_factory=list)
    shared_state: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def add_message(self, message: AgentMessage) -> None:
        """Append a message to the conversation history and track participants."""
        self.history.append(message)
        for participant in (message.sender_id, message.receiver_id):
            if participant not in self.participants:
                self.participants.append(participant)
        self.updated_at = datetime.now(timezone.utc)


class ContextManager:
    """Manages AgentContext instances keyed by conversation_id."""

    def __init__(self, persist_path: str | Path | None = None):
        self._contexts: dict[str, AgentContext] = {}
        self.persist_path = Path(persist_path) if persist_path else None
        if self.persist_path and self.persist_path.exists():
            self._load()

    def get_or_create(self, conversation_id: str) -> AgentContext:
        """Retrieve an existing conversation context or create a new one."""
        if conversation_id not in self._contexts:
            self._contexts[conversation_id] = AgentContext(conversation_id=conversation_id)
            self._save()
        return self._contexts[conversation_id]

    def get(self, conversation_id: str) -> AgentContext | None:
        """Retrieve an existing conversation context if present."""
        return self._contexts.get(conversation_id)

    def record_message(self, message: AgentMessage) -> AgentContext:
        """Record an AgentMessage in its conversation context."""
        ctx = self.get_or_create(message.conversation_id)
        ctx.add_message(message)
        self._save()
        return ctx

    def list_conversations(self) -> list[str]:
        """Return all tracked conversation IDs."""
        return list(self._contexts.keys())

    def _save(self) -> None:
        if not self.persist_path:
            return
        self.persist_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            conv_id: ctx.model_dump(mode="json")
            for conv_id, ctx in self._contexts.items()
        }
        self.persist_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _load(self) -> None:
        raw = json.loads(self.persist_path.read_text(encoding="utf-8"))
        self._contexts = {
            conv_id: AgentContext(**ctx_data)
            for conv_id, ctx_data in raw.items()
        }
