from typing import Any
from uuid import uuid4

from adapter_runtime.protocols.a2a_server import A2AServer
from adapter_runtime.registry.agent_card import AgentCard
from adapter_runtime.transport.http_client import HTTPClient
from communication.message_schema import AgentMessage


class A2AClient:
    """Agent-to-Agent (A2A) protocol client supporting in-process and HTTP transport."""

    def __init__(
        self,
        server: A2AServer | None = None,
        base_url: str | None = None,
        http_client: HTTPClient | None = None,
    ):
        if server is None and base_url is None:
            raise ValueError("A2AClient requires either an in-process A2AServer or a base_url")
        self.server = server
        self.base_url = base_url.rstrip("/") if base_url else None
        self.http_client = http_client or HTTPClient()

    async def discover_agent(self, agent_id: str) -> AgentCard | None:
        """Fetch an AgentCard from the A2A server."""
        if self.server is not None:
            return self.server.get_agent_card(agent_id)

        data = await self.http_client.get_json(f"{self.base_url}/agents/{agent_id}/card")
        return AgentCard(**data)

    async def send_message(
        self,
        message: AgentMessage,
        task_id: str | None = None,
    ) -> AgentMessage:
        """Send an AgentMessage as an A2A task and return the AgentMessage response."""
        payload: dict[str, Any] = {
            "id": task_id or f"task_{uuid4().hex[:8]}",
            "message": message.model_dump(mode="json"),
        }

        if self.server is not None:
            result = await self.server.handle_task_send(payload)
        else:
            result = await self.http_client.post_json(
                f"{self.base_url}/a2a/tasks/send",
                payload,
            )

        return AgentMessage(**result["message"])
