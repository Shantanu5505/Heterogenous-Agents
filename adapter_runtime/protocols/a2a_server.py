import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from adapter_runtime.core.runtime import AgentRuntime
from adapter_runtime.registry.agent_card import AgentCard
from adapter_runtime.registry.agent_registry import AgentRegistry
from communication.message_schema import AgentMessage, MessageType


class A2AServer:
    """Agent-to-Agent (A2A) protocol server wrapping AgentRegistry and AgentRuntime."""

    def __init__(
        self,
        registry: AgentRegistry,
        runtime: AgentRuntime,
        persist_path: str | Path | None = None,
    ):
        self.registry = registry
        self.runtime = runtime
        self.tasks: dict[str, dict[str, Any]] = {}
        self.persist_path = Path(persist_path) if persist_path else None
        if self.persist_path and self.persist_path.exists():
            self._load()

    def list_agent_cards(self) -> list[dict[str, Any]]:
        """Return all registered AgentCards in JSON-serializable form."""
        return [card.model_dump() for card in self.registry.list_agents()]

    def get_agent_card(self, agent_id: str) -> AgentCard | None:
        """Return the AgentCard for a specific agent."""
        return self.registry.get_agent(agent_id)

    async def handle_task_send(self, request: dict[str, Any]) -> dict[str, Any]:
        """Handle an A2A task/send request and route it through AgentRuntime."""
        task_id = request.get("id") or f"task_{uuid4().hex[:8]}"
        msg_data = request.get("message")

        if isinstance(msg_data, AgentMessage):
            agent_message = msg_data
        elif isinstance(msg_data, dict):
            agent_message = AgentMessage(
                message_id=msg_data.get("message_id", f"msg_{uuid4().hex[:8]}"),
                sender_id=msg_data["sender_id"],
                receiver_id=msg_data["receiver_id"],
                message_type=MessageType(msg_data.get("message_type", "proposal")),
                content=msg_data.get("content", {}),
                conversation_id=msg_data.get("conversation_id", task_id),
                metadata={**msg_data.get("metadata", {}), "protocol": "A2A"},
            )
        else:
            raise ValueError("A2A request must include a 'message' object")

        self.tasks[task_id] = {"id": task_id, "status": "working"}
        self._save()

        try:
            response = await self.runtime.route_message(agent_message)
            result = {
                "id": task_id,
                "status": "completed",
                "message": response.model_dump(mode="json"),
            }
            self.tasks[task_id] = result
            self._save()
            return result
        except Exception as exc:
            failed = {
                "id": task_id,
                "status": "failed",
                "error": str(exc),
            }
            self.tasks[task_id] = failed
            self._save()
            raise

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        """Retrieve a previously submitted A2A task record."""
        return self.tasks.get(task_id)

    def _save(self) -> None:
        if not self.persist_path:
            return
        self.persist_path.parent.mkdir(parents=True, exist_ok=True)
        self.persist_path.write_text(json.dumps(self.tasks, indent=2), encoding="utf-8")

    def _load(self) -> None:
        self.tasks = json.loads(self.persist_path.read_text(encoding="utf-8"))
