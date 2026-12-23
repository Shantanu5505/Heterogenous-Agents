from typing import Any

from adapter_runtime.core.agent_bridge import AgentBridge
from adapter_runtime.frameworks.autogen_adapter import AutoGenAdapter
from adapter_runtime.registry.agent_card import AgentCard
from models.gemini_model import GeminiModel
from policies.gamma_policy import GammaPolicy


class GammaAutoGenAgent:
    """Institution GAMMA agent modeled as an AutoGen conversational agent."""

    agent_id = "GAMMA"
    institution_name = "Gamma Institution"
    framework = "AutoGen"
    capabilities = ["verification", "analysis"]
    supported_protocols = ["A2A"]

    def __init__(
        self,
        policy: GammaPolicy | None = None,
        model: Any | None = None,
    ):
        self.policy = policy or GammaPolicy()
        self.model = model or GeminiModel()

    def generate_reply(
        self,
        messages: list[dict[str, Any]] | None = None,
        sender: Any = None,
    ) -> dict[str, Any]:
        """Generate an AutoGen-style reply from incoming conversational messages."""
        if not messages:
            return {
                "decision": "reject",
                "message_type": "rejection",
                "content": {"verified": False, "reason": "No messages provided"},
            }

        latest = messages[-1]
        raw_content = latest.get("content", {})
        payload = raw_content if isinstance(raw_content, dict) else {"value": raw_content}
        verification = self.policy.verify(payload)
        decision = verification["decision"]
        summary = self.model.generate(
            prompt=verification.get("reason", ""),
            context={"action": f"gamma_{decision}"},
        )
        return {
            "decision": decision,
            "message_type": decision,
            "content": {
                **verification,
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
            description="Handles evidence verification",
            capabilities=list(cls.capabilities),
            supported_protocols=list(cls.supported_protocols),
            endpoint=endpoint,
        )


def create_gamma_bridge(
    policy: GammaPolicy | None = None,
    model: Any | None = None,
) -> AgentBridge:
    """Create an AgentBridge wrapping GAMMA with AutoGenAdapter."""
    agent = GammaAutoGenAgent(policy=policy, model=model)
    adapter = AutoGenAdapter(
        agent_id=agent.agent_id,
        autogen_agent=agent,
        capabilities=agent.capabilities,
    )
    return AgentBridge(
        agent_id=agent.agent_id,
        framework=agent.framework,
        adapter=adapter,
    )
