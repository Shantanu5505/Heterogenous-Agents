
from abc import ABC
from typing import Any

from communication.message_schema import AgentMessage


class AgentBridge(ABC):

    def __init__(
        self,
        agent_id: str,
        framework: str,
        adapter: Any
    ):
        self.agent_id = agent_id
        self.framework = framework
        self.adapter = adapter
        self.status = "initialized"

    async def execute(
        self,
        message: AgentMessage
    ) -> AgentMessage:

        if message.receiver_id != self.agent_id:
            raise ValueError(
                f"Message is not intended for {self.agent_id}"
            )

        if self.status != "ready":
            raise RuntimeError(
                f"Agent {self.agent_id} is not ready"
            )

        response = await self.adapter.execute(message)

        return response

    def get_capabilities(self) -> list[str]:
        return self.adapter.get_capabilities()

    def activate(self):
        self.status = "ready"

    def deactivate(self):
        self.status = "offline"
