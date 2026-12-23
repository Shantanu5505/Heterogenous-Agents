
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adapter_runtime.registry.agent_card import AgentCard
from adapter_runtime.registry.agent_registry import AgentRegistry


def main():

    registry = AgentRegistry()

    # Create three institutional agent cards

    alpha = AgentCard(
        agent_id="ALPHA",
        institution_name="Alpha Institution",
        framework="LangGraph",
        description="Handles negotiation and financial analysis",
        capabilities=["negotiation", "analysis"],
        supported_protocols=["A2A"]
    )

    beta = AgentCard(
        agent_id="BETA",
        institution_name="Beta Institution",
        framework="CrewAI",
        description="Handles payment coordination",
        capabilities=["negotiation", "payment"],
        supported_protocols=["A2A", "MCP"]
    )

    gamma = AgentCard(
        agent_id="GAMMA",
        institution_name="Gamma Institution",
        framework="AutoGen",
        description="Handles evidence verification",
        capabilities=["verification", "analysis"],
        supported_protocols=["A2A"]
    )

    # Register agents

    registry.register_agent(alpha)
    registry.register_agent(beta)
    registry.register_agent(gamma)

    # List agents

    print("\nAll Registered Agents:")

    for agent in registry.list_agents():
        print(agent.agent_id, "-", agent.framework)

    # Search by ID

    print("\nSearching for BETA:")

    found_agent = registry.get_agent("BETA")
    print(found_agent.model_dump())

    # Discover by capability

    print("\nAgents with analysis capability:")

    results = registry.discover_by_capability("analysis")

    for agent in results:
        print(agent.agent_id)

    # Test duplicate registration

    print("\nTesting duplicate registration:")

    try:
        registry.register_agent(alpha)
    except ValueError as error:
        print("Duplicate prevented:", error)


if __name__ == "__main__":
    main()
