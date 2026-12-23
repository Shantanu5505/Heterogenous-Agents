
from typing import Any

from adapter_runtime.core.agent_bridge import AgentBridge
from adapter_runtime.frameworks.crewai_adapter import CrewAIAdapter
from adapter_runtime.registry.agent_card import AgentCard
from models.gemini_model import GeminiModel
from policies.beta_policy import BetaPolicy


class BetaCrewAIAgent:
    """Institution BETA agent modeled as a CrewAI task-execution crew."""

    agent_id = "BETA"
    institution_name = "Beta Institution"
    framework = "CrewAI"
    capabilities = ["negotiation", "payment"]
    supported_protocols = ["A2A", "MCP"]

    def __init__(
        self,
        policy: BetaPolicy | None = None,
        model: GeminiModel | None = None,
    ):
        self.policy = policy or BetaPolicy()
        self.model = model or GeminiModel()

    def kickoff(self, inputs: dict[str, Any]) -> dict[str, Any]:
        """Execute CrewAI-style task kickoff on incoming inputs."""

        payload = inputs.get("payload", {})
        msg_type = inputs.get("message_type", "proposal")

        if msg_type == "acceptance":
            return {
                "decision": "accept",
                "message_type": "acceptance",
                "output": {
                    "status": "Payment scheduled",
                    "agent": self.agent_id,
                    "amount": payload.get("amount"),
                    "currency": payload.get("currency", "USD"),
                },
            }

        evaluation = self.policy.evaluate(payload)
        decision = evaluation["decision"]

        summary = self.model.generate(
            prompt=evaluation.get("reason", ""),
            context={"action": f"beta_{decision}"},
        )

        return {
            "decision": decision,
            "message_type": decision,
            "output": {
                **evaluation,
                "agent": self.agent_id,
                "summary": summary,
            },
        }

    @classmethod
    def get_card(cls, endpoint: str | None = None) -> AgentCard:
        return AgentCard(
            agent_id=cls.agent_id,
            institution_name=cls.institution_name,
            framework=cls.framework,
            description="Handles payment coordination",
            capabilities=list(cls.capabilities),
            supported_protocols=list(cls.supported_protocols),
            endpoint=endpoint,
        )


def create_beta_bridge(
    policy: BetaPolicy | None = None,
    model: GeminiModel | None = None,
) -> AgentBridge:
    """Create an AgentBridge wrapping BETA with CrewAIAdapter."""

    agent = BetaCrewAIAgent(policy=policy, model=model)

    adapter = CrewAIAdapter(
        agent_id=agent.agent_id,
        crew_or_agent=agent,
        capabilities=agent.capabilities,
    )

    return AgentBridge(
        agent_id=agent.agent_id,
        framework=agent.framework,
        adapter=adapter,
    )
