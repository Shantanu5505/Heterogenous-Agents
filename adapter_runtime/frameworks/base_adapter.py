from abc import ABC, abstractmethod
from typing import Any
from uuid import uuid4

from communication.message_schema import AgentMessage, MessageType


class BaseFrameworkAdapter(ABC):
    """Base Universal Adapter translating between AgentMessage and framework-native formats."""

    def __init__(
        self,
        agent_id: str,
        framework_name: str,
        capabilities: list[str] | None = None,
    ):
        self.agent_id = agent_id
        self.framework_name = framework_name
        self.capabilities = list(capabilities or [])

    def get_capabilities(self) -> list[str]:
        """Return the capabilities exposed by this adapted agent."""
        return list(self.capabilities)

    @abstractmethod
    def translate_incoming(self, message: AgentMessage) -> Any:
        """Convert a canonical AgentMessage into the target framework's input format."""

    @abstractmethod
    def translate_outgoing(
        self,
        result: Any,
        original_message: AgentMessage,
    ) -> AgentMessage:
        """Convert the framework's output back into a canonical AgentMessage."""

    @abstractmethod
    async def execute(self, message: AgentMessage) -> AgentMessage:
        """Execute the adapted framework agent for an incoming AgentMessage."""

    @staticmethod
    def _resolve_message_type(raw_type: Any, default: MessageType = MessageType.RESPONSE) -> MessageType:
        """Map a raw string or MessageType to a valid MessageType enum."""
        if isinstance(raw_type, MessageType):
            return raw_type
        if isinstance(raw_type, str):
            normalized = raw_type.strip().lower()
            mapping = {
                "accept": MessageType.ACCEPTANCE,
                "acceptance": MessageType.ACCEPTANCE,
                "reject": MessageType.REJECTION,
                "rejection": MessageType.REJECTION,
                "counter": MessageType.COUNTER_PROPOSAL,
                "counter_proposal": MessageType.COUNTER_PROPOSAL,
                "proposal": MessageType.PROPOSAL,
                "information": MessageType.INFORMATION,
                "response": MessageType.RESPONSE,
            }
            if normalized in mapping:
                return mapping[normalized]
        return default

    def _build_response_message(
        self,
        original_message: AgentMessage,
        content: dict[str, Any],
        message_type: MessageType = MessageType.RESPONSE,
        extra_metadata: dict[str, Any] | None = None,
    ) -> AgentMessage:
        """Construct a canonical AgentMessage reply preserving conversation continuity."""
        metadata = {"framework": self.framework_name}
        if extra_metadata:
            metadata.update(extra_metadata)

        return AgentMessage(
            message_id=f"{self.agent_id}_{uuid4().hex[:8]}",
            sender_id=self.agent_id,
            receiver_id=original_message.sender_id,
            message_type=message_type,
            content=content,
            conversation_id=original_message.conversation_id,
            metadata=metadata,
        )
