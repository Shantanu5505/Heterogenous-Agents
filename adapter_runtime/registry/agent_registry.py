import json
from pathlib import Path

from adapter_runtime.registry.agent_card import AgentCard


class AgentRegistry:

    def __init__(self, persist_path: str | Path | None = None):
        self.agents: dict[str, AgentCard] = {}
        self.persist_path = Path(persist_path) if persist_path else None
        if self.persist_path and self.persist_path.exists():
            self._load()

    def register_agent(self, card: AgentCard):

        if card.agent_id in self.agents:
            raise ValueError(
                f"Agent {card.agent_id} is already registered"
            )

        self.agents[card.agent_id] = card
        self._save()

        print(f"Agent registered: {card.agent_id}")

    def get_agent(self, agent_id: str) -> AgentCard | None:

        return self.agents.get(agent_id)

    def discover_by_capability(
        self,
        capability: str
    ) -> list[AgentCard]:

        return [
            agent
            for agent in self.agents.values()
            if capability in agent.capabilities
        ]

    def list_agents(self) -> list[AgentCard]:

        return list(self.agents.values())

    def _save(self) -> None:
        if not self.persist_path:
            return
        self.persist_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            agent_id: card.model_dump(mode="json")
            for agent_id, card in self.agents.items()
        }
        self.persist_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _load(self) -> None:
        raw = json.loads(self.persist_path.read_text(encoding="utf-8"))
        self.agents = {
            agent_id: AgentCard(**card_data)
            for agent_id, card_data in raw.items()
        }
