from typing import Any

from adapter_runtime.core.agent_bridge import AgentBridge
from adapter_runtime.frameworks.langgraph_adapter import LangGraphAdapter
from adapter_runtime.registry.agent_card import AgentCard
from models.mock_model import MockModel
from policies.alpha_policy import AlphaPolicy


class AlphaLangGraphAgent:
    """Institution ALPHA agent modeled as a LangGraph state-graph workflow."""

    agent_id = "ALPHA"
    institution_name = "Alpha Institution"
    framework = "LangGraph"
    capabilities = ["negotiation", "analysis"]
    supported_protocols = ["A2A"]

    def __init__(
        self,
        policy: AlphaPolicy | None = None,
        model: MockModel | None = None,
    ):
        self.policy = policy or AlphaPolicy()
        self.model = model or MockModel("alpha-langgraph-mock")

    def _analyze_node(self, state: dict[str, Any]) -> dict[str, Any]:
        payload = state.get("payload", {})
        evaluation = self.policy.evaluate(payload)
        return {**state, "analysis": evaluation}

    def _decide_node(self, state: dict[str, Any]) -> dict[str, Any]:
        analysis = state["analysis"]
        decision = analysis["decision"]
        summary = self.model.generate(
            prompt=analysis.get("reason", ""),
            context={"action": f"alpha_{decision}"},
        )
        return {
            **state,
            "decision": decision,
            "message_type": decision,
            "response": {
                **analysis,
                "agent": self.agent_id,
                "summary": summary,
            },
        }

    def invoke(self, state: dict[str, Any]) -> dict[str, Any]:
        """Execute the LangGraph-style state transitions."""
        analyzed = self._analyze_node(state)
        return self._decide_node(analyzed)

    @classmethod
    def get_card(cls, endpoint: str | None = None) -> AgentCard:
        return AgentCard(
            agent_id=cls.agent_id,
            institution_name=cls.institution_name,
            framework=cls.framework,
            description="Handles negotiation and financial analysis",
            capabilities=list(cls.capabilities),
            supported_protocols=list(cls.supported_protocols),
            endpoint=endpoint,
        )


def create_alpha_bridge(
    policy: AlphaPolicy | None = None,
    model: MockModel | None = None,
) -> AgentBridge:
    """Create an AgentBridge wrapping ALPHA with LangGraphAdapter."""
    agent = AlphaLangGraphAgent(policy=policy, model=model)
    adapter = LangGraphAdapter(
        agent_id=agent.agent_id,
        graph_or_agent=agent,
        capabilities=agent.capabilities,
    )
    return AgentBridge(
        agent_id=agent.agent_id,
        framework=agent.framework,
        adapter=adapter,
    )
