import inspect
import json
from typing import Any

from adapter_runtime.frameworks.base_adapter import BaseFrameworkAdapter
from communication.message_schema import AgentMessage, MessageType


class AutoGenAdapter(BaseFrameworkAdapter):
    """Universal Adapter for AutoGen conversational agents (classic and autogen-agentchat)."""

    def __init__(
        self,
        agent_id: str,
        autogen_agent: Any,
        capabilities: list[str] | None = None,
    ):
        super().__init__(
            agent_id=agent_id,
            framework_name="AutoGen",
            capabilities=capabilities or ["verification", "analysis"],
        )
        self.agent = autogen_agent

    def translate_incoming(self, message: AgentMessage) -> list[dict[str, Any]]:
        """Convert an AgentMessage into AutoGen's conversational message list."""
        return [
            {
                "role": "user",
                "name": message.sender_id,
                "content": message.content,
                "message_type": message.message_type.value,
                "conversation_id": message.conversation_id,
                "metadata": dict(message.metadata),
            }
        ]

    def translate_outgoing(
        self,
        result: Any,
        original_message: AgentMessage,
    ) -> AgentMessage:
        """Convert an AutoGen reply (dict, str, or autogen-agentchat Response) into AgentMessage."""
        if isinstance(result, AgentMessage):
            return result

        # Handle autogen_agentchat.base.Response (has .chat_message)
        if hasattr(result, "chat_message") and hasattr(result.chat_message, "content"):
            raw_content = result.chat_message.content
            if isinstance(raw_content, str):
                try:
                    result = json.loads(raw_content)
                except json.JSONDecodeError:
                    result = {"result": raw_content}
            else:
                result = raw_content

        if isinstance(result, dict):
            raw_type = result.get("message_type") or result.get("decision")
            msg_type = self._resolve_message_type(raw_type, MessageType.RESPONSE)
            content = result.get("content") if isinstance(result.get("content"), dict) else result
            return self._build_response_message(
                original_message=original_message,
                content=content,
                message_type=msg_type,
                extra_metadata={"adapter": "AutoGenAdapter"},
            )

        return self._build_response_message(
            original_message=original_message,
            content={"result": str(result)},
            message_type=MessageType.RESPONSE,
            extra_metadata={"adapter": "AutoGenAdapter"},
        )

    async def execute(self, message: AgentMessage) -> AgentMessage:
        """Execute the underlying AutoGen agent via on_messages, generate_reply, or callable."""
        messages = self.translate_incoming(message)

        if hasattr(self.agent, "on_messages"):
            from autogen_agentchat.messages import TextMessage
            from autogen_core import CancellationToken

            chat_messages = [
                TextMessage(
                    content=json.dumps(messages[0]),
                    source=message.sender_id,
                )
            ]
            result = await self.agent.on_messages(
                chat_messages,
                CancellationToken(),
            )
        elif hasattr(self.agent, "a_generate_reply"):
            result = await self.agent.a_generate_reply(messages=messages)
        elif hasattr(self.agent, "generate_reply"):
            result = self.agent.generate_reply(messages=messages)
            if inspect.isawaitable(result):
                result = await result
        elif callable(self.agent):
            result = self.agent(messages)
            if inspect.isawaitable(result):
                result = await result
        else:
            raise TypeError(
                f"AutoGenAdapter target for {self.agent_id} must be callable or expose on_messages/generate_reply"
            )

        return self.translate_outgoing(result, message)
