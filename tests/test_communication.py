import asyncio

from agents.institution_alpha.agent import AlphaLangGraphAgent, create_alpha_bridge
from agents.institution_beta.agent import BetaCrewAIAgent, create_beta_bridge
from agents.institution_gamma.agent import GammaAutoGenAgent, create_gamma_bridge
from communication.communication_manager import CommunicationManager
from communication.message_schema import AgentMessage, MessageType


def test_communication_manager_routes_and_tracks_context():
    comm = CommunicationManager()
    comm.register_agent(AlphaLangGraphAgent.get_card(), create_alpha_bridge())
    comm.register_agent(BetaCrewAIAgent.get_card(), create_beta_bridge())
    comm.register_agent(GammaAutoGenAgent.get_card(), create_gamma_bridge())

    msg = AgentMessage(
        message_id="COMM_1",
        sender_id="ALPHA",
        receiver_id="GAMMA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 45000, "currency": "USD"},
        conversation_id="CONV_COMM_1",
    )

    response = asyncio.run(comm.send_message(msg))
    assert response.sender_id == "GAMMA"
    assert response.receiver_id == "ALPHA"
    assert response.message_type == MessageType.ACCEPTANCE

    ctx = comm.get_context("CONV_COMM_1")
    assert ctx is not None
    assert len(ctx.history) == 2
    assert set(ctx.participants) == {"ALPHA", "GAMMA"}
    assert len(comm.logging_middleware.events) == 2
