import asyncio

import pytest

from agents.institution_alpha.agent import AlphaLangGraphAgent, create_alpha_bridge
from agents.institution_beta.agent import BetaCrewAIAgent, create_beta_bridge
from agents.institution_gamma.agent import GammaAutoGenAgent, create_gamma_bridge
from communication.communication_manager import CommunicationManager
from communication.message_schema import AgentMessage, MessageType
from policies.alpha_policy import AlphaPolicy
from policies.beta_policy import BetaPolicy


def _setup_three_agents(
    alpha_policy: AlphaPolicy | None = None,
    beta_policy: BetaPolicy | None = None,
) -> CommunicationManager:
    comm = CommunicationManager()
    comm.register_agent(AlphaLangGraphAgent.get_card(), create_alpha_bridge(policy=alpha_policy))
    comm.register_agent(BetaCrewAIAgent.get_card(), create_beta_bridge(policy=beta_policy))
    comm.register_agent(GammaAutoGenAgent.get_card(), create_gamma_bridge())
    return comm


def test_two_agent_negotiation_backward_compatible():
    comm = CommunicationManager()
    comm.register_agent(AlphaLangGraphAgent.get_card(), create_alpha_bridge())
    comm.register_agent(BetaCrewAIAgent.get_card(), create_beta_bridge())

    initial = AgentMessage(
        message_id="NEG_2A",
        sender_id="ALPHA",
        receiver_id="BETA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 30000, "currency": "USD"},
        conversation_id="CONV_NEG_2A",
    )

    transcript = asyncio.run(comm.run_negotiation(initial, max_rounds=6))
    assert len(transcript) >= 2
    assert any(m.message_type == MessageType.COUNTER_PROPOSAL for m in transcript)
    assert transcript[-1].message_type == MessageType.ACCEPTANCE
    assert 10000 <= transcript[-1].content["amount"] <= 60000


def test_three_agent_negotiation_counter_acceptance_and_gamma_verification():
    comm = _setup_three_agents()

    initial = AgentMessage(
        message_id="NEG_3A",
        sender_id="ALPHA",
        receiver_id="BETA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 30000, "currency": "USD"},
        conversation_id="CONV_NEG_3A",
    )

    transcript = asyncio.run(comm.run_negotiation(initial, max_rounds=6))
    assert any(m.message_type == MessageType.COUNTER_PROPOSAL for m in transcript)
    assert transcript[-1].sender_id == "GAMMA"
    assert transcript[-1].message_type == MessageType.ACCEPTANCE
    assert transcript[-1].content["verified"] is True

    ctx = comm.get_context("CONV_NEG_3A")
    assert ctx is not None
    assert set(ctx.participants) == {"ALPHA", "BETA", "GAMMA"}
    assert len(ctx.history) == len(transcript)


def test_three_agent_negotiation_rejection_by_beta():
    comm = _setup_three_agents()

    initial = AgentMessage(
        message_id="NEG_REJ_BETA",
        sender_id="ALPHA",
        receiver_id="BETA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 50000, "currency": "EUR"},
        conversation_id="CONV_NEG_REJ_BETA",
    )

    transcript = asyncio.run(comm.run_negotiation(initial, max_rounds=4))
    assert transcript[-1].sender_id == "BETA"
    assert transcript[-1].message_type == MessageType.REJECTION
    # GAMMA verification should not run when negotiation ends in rejection
    assert all(m.sender_id != "GAMMA" for m in transcript)


def test_three_agent_negotiation_rejection_by_gamma_verification():
    # ALPHA and BETA allow 150000, but GAMMA's max_verified_amount is 100000
    comm = _setup_three_agents(
        alpha_policy=AlphaPolicy(min_budget=10000, max_budget=200000),
        beta_policy=BetaPolicy(min_acceptable=40000, max_acceptable=200000),
    )

    initial = AgentMessage(
        message_id="NEG_REJ_GAMMA",
        sender_id="ALPHA",
        receiver_id="BETA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 150000, "currency": "USD"},
        conversation_id="CONV_NEG_REJ_GAMMA",
    )

    transcript = asyncio.run(comm.run_negotiation(initial, max_rounds=4))
    assert transcript[-1].sender_id == "GAMMA"
    assert transcript[-1].message_type == MessageType.REJECTION
    assert transcript[-1].content["verified"] is False


def test_negotiation_invalid_max_rounds_and_unknown_agent():
    comm = _setup_three_agents()
    bad_msg = AgentMessage(
        message_id="NEG_BAD",
        sender_id="ALPHA",
        receiver_id="UNKNOWN",
        message_type=MessageType.PROPOSAL,
        content={"amount": 50000, "currency": "USD"},
        conversation_id="CONV_NEG_BAD",
    )

    with pytest.raises(ValueError, match="max_rounds"):
        asyncio.run(comm.run_negotiation(bad_msg, max_rounds=0))

    with pytest.raises(ValueError, match="UNKNOWN"):
        asyncio.run(comm.run_negotiation(bad_msg, max_rounds=2))
