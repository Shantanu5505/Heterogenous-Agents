import asyncio

from agents.institution_alpha.agent import AlphaLangGraphAgent, create_alpha_bridge
from agents.institution_beta.agent import BetaCrewAIAgent, create_beta_bridge
from agents.institution_gamma.agent import GammaAutoGenAgent, create_gamma_bridge
from communication.communication_manager import CommunicationManager
from communication.message_schema import AgentMessage, MessageType


def test_three_heterogeneous_agents_interoperate():
    comm = CommunicationManager()
    comm.register_agent(AlphaLangGraphAgent.get_card(), create_alpha_bridge())
    comm.register_agent(BetaCrewAIAgent.get_card(), create_beta_bridge())
    comm.register_agent(GammaAutoGenAgent.get_card(), create_gamma_bridge())

    # 1. ALPHA (LangGraph) -> BETA (CrewAI)
    to_beta = AgentMessage(
        message_id="INTEROP_1",
        sender_id="ALPHA",
        receiver_id="BETA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 50000, "currency": "USD"},
        conversation_id="CONV_INTEROP",
    )
    beta_reply = asyncio.run(comm.send_message(to_beta))
    assert beta_reply.sender_id == "BETA"
    assert beta_reply.metadata["framework"] == "CrewAI"
    assert beta_reply.message_type == MessageType.ACCEPTANCE

    # 2. BETA (CrewAI) -> GAMMA (AutoGen) for evidence verification
    to_gamma = AgentMessage(
        message_id="INTEROP_2",
        sender_id="BETA",
        receiver_id="GAMMA",
        message_type=MessageType.INFORMATION,
        content={"amount": 50000, "currency": "USD"},
        conversation_id="CONV_INTEROP",
    )
    gamma_reply = asyncio.run(comm.send_message(to_gamma))
    assert gamma_reply.sender_id == "GAMMA"
    assert gamma_reply.metadata["framework"] == "AutoGen"
    assert gamma_reply.content["verified"] is True

    # 3. GAMMA (AutoGen) -> ALPHA (LangGraph)
    to_alpha = AgentMessage(
        message_id="INTEROP_3",
        sender_id="GAMMA",
        receiver_id="ALPHA",
        message_type=MessageType.INFORMATION,
        content={"amount": 50000, "currency": "USD"},
        conversation_id="CONV_INTEROP",
    )
    alpha_reply = asyncio.run(comm.send_message(to_alpha))
    assert alpha_reply.sender_id == "ALPHA"
    assert alpha_reply.metadata["framework"] == "LangGraph"
    assert alpha_reply.message_type == MessageType.ACCEPTANCE

    ctx = comm.get_context("CONV_INTEROP")
    assert ctx is not None
    assert len(ctx.history) == 6
    assert set(ctx.participants) == {"ALPHA", "BETA", "GAMMA"}
