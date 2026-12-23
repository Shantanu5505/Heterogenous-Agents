
import sys
from pathlib import Path
import asyncio

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from communication.message_schema import AgentMessage, MessageType
from adapter_runtime.core.agent_bridge import AgentBridge
from adapter_runtime.core.runtime import AgentRuntime


class DummyAdapter:

    def __init__(self, agent_id):
        self.agent_id = agent_id

    async def execute(self, message):
        return AgentMessage(
            message_id=f"{self.agent_id}_RESPONSE",
            sender_id=self.agent_id,
            receiver_id=message.sender_id,
            message_type=MessageType.RESPONSE,
            content={"status": "Message processed"},
            conversation_id=message.conversation_id
        )

    def get_capabilities(self):
        return ["negotiation", "communication"]


async def main():

    runtime = AgentRuntime()

    # Create three independent agent bridges
    alpha = AgentBridge("ALPHA", "LangGraph", DummyAdapter("ALPHA"))
    beta = AgentBridge("BETA", "CrewAI", DummyAdapter("BETA"))
    gamma = AgentBridge("GAMMA", "AutoGen", DummyAdapter("GAMMA"))

    # Activate agents
    alpha.activate()
    beta.activate()
    gamma.activate()

    # Register agents
    runtime.register_agent(alpha)
    runtime.register_agent(beta)
    runtime.register_agent(gamma)

    print("\nRegistered Agents:", runtime.list_agents())

    # Send a message from ALPHA to BETA
    message = AgentMessage(
        message_id="MSG001",
        sender_id="ALPHA",
        receiver_id="BETA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 50000, "currency": "USD"},
        conversation_id="CONV001"
    )

    response = await runtime.route_message(message)

    print("\nRuntime Response:")
    print(response.model_dump_json(indent=4))


asyncio.run(main())
