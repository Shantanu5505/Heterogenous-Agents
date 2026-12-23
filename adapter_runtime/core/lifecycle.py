from typing import Any

from adapter_runtime.core.agent_bridge import AgentBridge


class LifecycleManager:
    """Manages activation, deactivation, and health checks of AgentBridge instances."""

    def __init__(self):
        self._bridges: dict[str, AgentBridge] = {}

    def register(self, bridge: AgentBridge, auto_activate: bool = True) -> None:
        """Register an AgentBridge and optionally activate it."""
        self._bridges[bridge.agent_id] = bridge
        if auto_activate:
            bridge.activate()

    def activate_agent(self, agent_id: str) -> None:
        """Transition a registered agent to ready state."""
        bridge = self._get_bridge(agent_id)
        bridge.activate()

    def deactivate_agent(self, agent_id: str) -> None:
        """Transition a registered agent to offline state."""
        bridge = self._get_bridge(agent_id)
        bridge.deactivate()

    def activate_all(self) -> None:
        """Activate all registered agents."""
        for bridge in self._bridges.values():
            bridge.activate()

    def shutdown_all(self) -> None:
        """Deactivate all registered agents."""
        for bridge in self._bridges.values():
            bridge.deactivate()

    def health_check(self) -> dict[str, dict[str, Any]]:
        """Return current status and framework metadata for all managed agents."""
        return {
            agent_id: {
                "status": bridge.status,
                "framework": bridge.framework,
                "capabilities": bridge.get_capabilities(),
            }
            for agent_id, bridge in self._bridges.items()
        }

    def _get_bridge(self, agent_id: str) -> AgentBridge:
        if agent_id not in self._bridges:
            raise ValueError(f"Agent {agent_id} is not managed by LifecycleManager")
        return self._bridges[agent_id]
