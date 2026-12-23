import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


import asyncio

from communication.message_schema import AgentMessage, MessageType
from adapter_runtime.core.agent_bridge import AgentBridge


class DummyAdapter:

    async def execute(self, message: AgentMessage) -> AgentMessage:
        return AgentMessage(
            message_id="MSG002",
            sender_id="BETA",
            receiver_id=message.sender_id,
            message_type=MessageType.RESPONSE,
            content={"status": "Proposal received"},
            conversation_id=message.conversation_id
        )

    def get_capabilities(self):
        return ["negotiation", "proposal_handling"]


async def main():

    adapter = DummyAdapter()

    bridge = AgentBridge(
        agent_id="BETA",
        framework="CrewAI",
        adapter=adapter
    )

    bridge.activate()

    message = AgentMessage(
        message_id="MSG001",
        sender_id="ALPHA",
        receiver_id="BETA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 50000, "currency": "USD"},
        conversation_id="CONV001"
    )

    response = await bridge.execute(message)

    print("Bridge Status:", bridge.status)
    print("Agent Framework:", bridge.framework)
    print("Agent Capabilities:", bridge.get_capabilities())
    print("Response:", response.model_dump_json(indent=4))


asyncio.run(main())
