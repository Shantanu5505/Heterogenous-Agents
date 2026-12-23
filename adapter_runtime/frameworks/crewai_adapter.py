import inspect
from typing import Any

from adapter_runtime.frameworks.base_adapter import BaseFrameworkAdapter
from communication.message_schema import AgentMessage, MessageType


class CrewAIAdapter(BaseFrameworkAdapter):
    """Universal Adapter for CrewAI crews and task-based agents."""

    def __init__(
        self,
        agent_id: str,
        crew_or_agent: Any,
        capabilities: list[str] | None = None,
    ):
        super().__init__(
            agent_id=agent_id,
            framework_name="CrewAI",
            capabilities=capabilities or ["negotiation", "payment"],
        )
        self.crew = crew_or_agent

    def translate_incoming(self, message: AgentMessage) -> dict[str, Any]:
        """Convert an AgentMessage into CrewAI kickoff inputs."""
        return {
            "message_id": message.message_id,
            "sender": message.sender_id,
            "receiver": message.receiver_id,
            "message_type": message.message_type.value,
            "payload": dict(message.content),
            "conversation_id": message.conversation_id,
            "metadata": dict(message.metadata),
        }

    def translate_outgoing(
        self,
        result: Any,
        original_message: AgentMessage,
    ) -> AgentMessage:
        """Convert a CrewAI CrewOutput or dict into an AgentMessage."""
        if isinstance(result, AgentMessage):
            return result

        if hasattr(result, "json_dict") and isinstance(result.json_dict, dict):
            result = result.json_dict
        elif hasattr(result, "raw") and not isinstance(result, dict):
            result = {"raw": result.raw}

        if isinstance(result, dict):
            raw_type = result.get("message_type") or result.get("decision")
            msg_type = self._resolve_message_type(raw_type, MessageType.RESPONSE)
            content = result.get("output") or result.get("payload") or result
            if not isinstance(content, dict):
                content = {"result": content}
            return self._build_response_message(
                original_message=original_message,
                content=content,
                message_type=msg_type,
                extra_metadata={"adapter": "CrewAIAdapter"},
            )

        return self._build_response_message(
            original_message=original_message,
            content={"result": str(result)},
            message_type=MessageType.RESPONSE,
            extra_metadata={"adapter": "CrewAIAdapter"},
        )

    async def execute(self, message: AgentMessage) -> AgentMessage:
        """Execute the underlying CrewAI crew/agent with input/output translation."""
        inputs = self.translate_incoming(message)

        if hasattr(self.crew, "kickoff_async"):
            result = await self.crew.kickoff_async(inputs=inputs)
        elif hasattr(self.crew, "kickoff"):
            result = self.crew.kickoff(inputs=inputs)
            if inspect.isawaitable(result):
                result = await result
        elif hasattr(self.crew, "execute_task"):
            result = self.crew.execute_task(inputs)
            if inspect.isawaitable(result):
                result = await result
        elif callable(self.crew):
            result = self.crew(inputs)
            if inspect.isawaitable(result):
                result = await result
        else:
            raise TypeError(
                f"CrewAIAdapter target for {self.agent_id} must be callable or expose kickoff/kickoff_async"
            )

        return self.translate_outgoing(result, message)
