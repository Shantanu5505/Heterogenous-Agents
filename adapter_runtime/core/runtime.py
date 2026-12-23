
from communication.message_schema import AgentMessage
from adapter_runtime.core.agent_bridge import AgentBridge


class AgentRuntime:

    def __init__(self):
        self.agents: dict[str, AgentBridge] = {}

    def register_agent(self, bridge: AgentBridge):
        agent_id = bridge.agent_id

        if agent_id in self.agents:
            raise ValueError(
                f"Agent {agent_id} is already registered"
            )

        self.agents[agent_id] = bridge

        print(f"Agent registered: {agent_id}")

    async def route_message(
        self,
        message: AgentMessage
    ) -> AgentMessage:

        receiver_id = message.receiver_id

        if receiver_id not in self.agents:
            raise ValueError(
                f"Agent {receiver_id} is not registered"
            )

        receiver = self.agents[receiver_id]

        response = await receiver.execute(message)

        return response

    def list_agents(self) -> list[str]:
        return list(self.agents.keys())
