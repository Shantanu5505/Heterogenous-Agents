import inspect
from typing import Any

from adapter_runtime.frameworks.base_adapter import BaseFrameworkAdapter
from communication.message_schema import AgentMessage, MessageType


class LangGraphAdapter(BaseFrameworkAdapter):
    """Universal Adapter for LangGraph state-graph agents."""

    def __init__(
        self,
        agent_id: str,
        graph_or_agent: Any,
        capabilities: list[str] | None = None,
    ):
        super().__init__(
            agent_id=agent_id,
            framework_name="LangGraph",
            capabilities=capabilities or ["negotiation", "analysis"],
        )
        self.graph = graph_or_agent

    def translate_incoming(self, message: AgentMessage) -> dict[str, Any]:
        """Convert an AgentMessage into a LangGraph state dictionary."""
        return {
            "messages": [
                {
                    "role": "user",
                    "sender": message.sender_id,
                    "content": message.content,
                }
            ],
            "message_id": message.message_id,
            "sender_id": message.sender_id,
            "receiver_id": message.receiver_id,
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
        """Convert a LangGraph output state into an AgentMessage."""
        if isinstance(result, AgentMessage):
            return result

        if isinstance(result, dict):
            raw_type = result.get("message_type") or result.get("decision")
            msg_type = self._resolve_message_type(raw_type, MessageType.RESPONSE)
            content = result.get("response") or result.get("output") or result.get("payload")
            if not isinstance(content, dict):
                content = {"result": content if content is not None else result}
            return self._build_response_message(
                original_message=original_message,
                content=content,
                message_type=msg_type,
                extra_metadata={"adapter": "LangGraphAdapter"},
            )

        return self._build_response_message(
            original_message=original_message,
            content={"result": str(result)},
            message_type=MessageType.RESPONSE,
            extra_metadata={"adapter": "LangGraphAdapter"},
        )

    async def execute(self, message: AgentMessage) -> AgentMessage:
        """Execute the underlying LangGraph graph/agent with state translation."""
        state = self.translate_incoming(message)

        if hasattr(self.graph, "ainvoke"):
            result = await self.graph.ainvoke(state)
        elif hasattr(self.graph, "invoke"):
            result = self.graph.invoke(state)
            if inspect.isawaitable(result):
                result = await result
        elif callable(self.graph):
            result = self.graph(state)
            if inspect.isawaitable(result):
                result = await result
        else:
            raise TypeError(
                f"LangGraphAdapter target for {self.agent_id} must be callable or expose invoke/ainvoke"
            )

        return self.translate_outgoing(result, message)
