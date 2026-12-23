from uuid import uuid4

from adapter_runtime.core.agent_bridge import AgentBridge
from adapter_runtime.core.agent_context import AgentContext, ContextManager
from adapter_runtime.core.lifecycle import LifecycleManager
from adapter_runtime.core.runtime import AgentRuntime
from adapter_runtime.middleware.logging import LoggingMiddleware
from adapter_runtime.registry.agent_card import AgentCard
from adapter_runtime.registry.agent_registry import AgentRegistry
from communication.message_schema import AgentMessage, MessageType


class CommunicationManager:
    """Coordinates registry, runtime routing, lifecycle, and conversation context."""

    def __init__(
        self,
        registry: AgentRegistry | None = None,
        runtime: AgentRuntime | None = None,
        context_manager: ContextManager | None = None,
        lifecycle_manager: LifecycleManager | None = None,
        logging_middleware: LoggingMiddleware | None = None,
    ):
        self.registry = registry or AgentRegistry()
        self.runtime = runtime or AgentRuntime()
        self.context_manager = context_manager or ContextManager()
        self.lifecycle_manager = lifecycle_manager or LifecycleManager()
        self.logging_middleware = logging_middleware or LoggingMiddleware()

    def register_agent(
        self,
        card: AgentCard,
        bridge: AgentBridge,
        auto_activate: bool = True,
    ) -> None:
        """Register an agent's card, bridge, and lifecycle state."""
        self.registry.register_agent(card)
        self.runtime.register_agent(bridge)
        self.lifecycle_manager.register(bridge, auto_activate=auto_activate)

    async def send_message(self, message: AgentMessage) -> AgentMessage:
        """Route a message through AgentRuntime while tracking context and logs."""
        self.logging_middleware.log_message("OUTBOUND", message)
        self.context_manager.record_message(message)

        response = await self.runtime.route_message(message)

        self.logging_middleware.log_message("INBOUND", response)
        self.context_manager.record_message(response)
        return response

    async def run_negotiation(
        self,
        initial_message: AgentMessage,
        max_rounds: int = 5,
        verifier_id: str | None = "GAMMA",
    ) -> list[AgentMessage]:
        """Run a multi-turn negotiation and optional independent third-agent verification."""
        if max_rounds < 1:
            raise ValueError("max_rounds must be at least 1")

        transcript: list[AgentMessage] = []
        current_message = initial_message
        terminal_types = {MessageType.ACCEPTANCE, MessageType.REJECTION}
        final_response: AgentMessage | None = None

        for _ in range(max_rounds):
            transcript.append(current_message)
            response = await self.send_message(current_message)
            transcript.append(response)
            final_response = response

            if response.message_type in terminal_types:
                break

            current_message = AgentMessage(
                message_id=f"TURN_{len(transcript) + 1}",
                sender_id=response.sender_id,
                receiver_id=response.receiver_id,
                message_type=response.message_type,
                content=response.content,
                conversation_id=response.conversation_id,
                metadata=response.metadata,
            )

        if (
            final_response is not None
            and final_response.message_type == MessageType.ACCEPTANCE
            and verifier_id
            and verifier_id in self.runtime.agents
            and verifier_id not in {final_response.sender_id, final_response.receiver_id}
        ):
            verification_request = AgentMessage(
                message_id=f"VERIFY_{uuid4().hex[:8]}",
                sender_id=final_response.sender_id,
                receiver_id=verifier_id,
                message_type=MessageType.INFORMATION,
                content=dict(final_response.content),
                conversation_id=final_response.conversation_id,
                metadata={**final_response.metadata, "stage": "independent_verification"},
            )
            transcript.append(verification_request)
            verdict = await self.send_message(verification_request)
            transcript.append(verdict)

        return transcript

    def get_context(self, conversation_id: str) -> AgentContext | None:
        """Return the tracked conversation context for a conversation_id."""
        return self.context_manager.get(conversation_id)
