
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# 1. Define the types of messages agents can exchange
class MessageType(str, Enum):
    PROPOSAL = "proposal"
    RESPONSE = "response"
    COUNTER_PROPOSAL = "counter_proposal"
    ACCEPTANCE = "acceptance"
    REJECTION = "rejection"
    INFORMATION = "information"


# 2. Define the common message structure
class AgentMessage(BaseModel):
    message_id: str
    sender_id: str
    receiver_id: str

    message_type: MessageType

    content: dict[str, Any]

    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    conversation_id: str

    metadata: dict[str, Any] = Field(default_factory=dict)
