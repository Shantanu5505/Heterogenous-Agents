import asyncio
import json
from typing import TypedDict

import pytest

from adapter_runtime.frameworks.autogen_adapter import AutoGenAdapter
from adapter_runtime.frameworks.crewai_adapter import CrewAIAdapter
from adapter_runtime.frameworks.langgraph_adapter import LangGraphAdapter
from adapters.autogen_adapter import AutoGenAdapter as TopLevelAutoGenAdapter
from adapters.crewai_adapter import CrewAIAdapter as TopLevelCrewAIAdapter
from adapters.langgraph_adapter import LangGraphAdapter as TopLevelLangGraphAdapter
from agents.institution_alpha.agent import AlphaLangGraphAgent
from agents.institution_beta.agent import BetaCrewAIAgent
from agents.institution_gamma.agent import GammaAutoGenAgent
from communication.message_schema import AgentMessage, MessageType
from policies.alpha_policy import AlphaPolicy
from policies.gamma_policy import GammaPolicy


def test_adapter_reexports():
    assert LangGraphAdapter is TopLevelLangGraphAdapter
    assert CrewAIAdapter is TopLevelCrewAIAdapter
    assert AutoGenAdapter is TopLevelAutoGenAdapter


def test_langgraph_adapter_translation_and_execution():
    adapter = LangGraphAdapter("ALPHA", AlphaLangGraphAgent())
    msg = AgentMessage(
        message_id="M1",
        sender_id="BETA",
        receiver_id="ALPHA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 50000, "currency": "USD"},
        conversation_id="CONV_LG",
    )

    state = adapter.translate_incoming(msg)
    assert state["sender_id"] == "BETA"
    assert state["payload"]["amount"] == 50000

    response = asyncio.run(adapter.execute(msg))
    assert response.sender_id == "ALPHA"
    assert response.receiver_id == "BETA"
    assert response.message_type == MessageType.ACCEPTANCE
    assert response.metadata["framework"] == "LangGraph"


def test_crewai_adapter_translation_and_execution():
    adapter = CrewAIAdapter("BETA", BetaCrewAIAgent())
    msg = AgentMessage(
        message_id="M2",
        sender_id="ALPHA",
        receiver_id="BETA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 50000, "currency": "USD"},
        conversation_id="CONV_CR",
    )

    inputs = adapter.translate_incoming(msg)
    assert inputs["sender"] == "ALPHA"
    assert inputs["payload"]["currency"] == "USD"

    response = asyncio.run(adapter.execute(msg))
    assert response.sender_id == "BETA"
    assert response.receiver_id == "ALPHA"
    assert response.message_type == MessageType.ACCEPTANCE
    assert response.metadata["framework"] == "CrewAI"


def test_autogen_adapter_translation_and_execution():
    adapter = AutoGenAdapter("GAMMA", GammaAutoGenAgent())
    msg = AgentMessage(
        message_id="M3",
        sender_id="ALPHA",
        receiver_id="GAMMA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 50000, "currency": "USD"},
        conversation_id="CONV_AG",
    )

    chat_msgs = adapter.translate_incoming(msg)
    assert isinstance(chat_msgs, list)
    assert chat_msgs[0]["name"] == "ALPHA"

    response = asyncio.run(adapter.execute(msg))
    assert response.sender_id == "GAMMA"
    assert response.receiver_id == "ALPHA"
    assert response.message_type == MessageType.ACCEPTANCE
    assert response.content["verified"] is True
    assert response.metadata["framework"] == "AutoGen"


def test_real_langgraph_sdk_stategraph_execution():
    langgraph_graph = pytest.importorskip("langgraph.graph")

    class GraphState(TypedDict, total=False):
        payload: dict
        decision: str
        message_type: str
        response: dict

    policy = AlphaPolicy()

    def evaluate_node(state: GraphState) -> GraphState:
        result = policy.evaluate(state["payload"])
        return {
            "decision": result["decision"],
            "message_type": result["decision"],
            "response": result,
        }

    builder = langgraph_graph.StateGraph(GraphState)
    builder.add_node("evaluate", evaluate_node)
    builder.set_entry_point("evaluate")
    builder.set_finish_point("evaluate")
    compiled_graph = builder.compile()

    adapter = LangGraphAdapter("ALPHA", compiled_graph)
    msg = AgentMessage(
        message_id="REAL_LG_1",
        sender_id="BETA",
        receiver_id="ALPHA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 48000, "currency": "USD"},
        conversation_id="CONV_REAL_LG",
    )
    response = asyncio.run(adapter.execute(msg))
    assert response.sender_id == "ALPHA"
    assert response.message_type == MessageType.ACCEPTANCE
    assert response.content["amount"] == 48000.0
    assert response.metadata["framework"] == "LangGraph"


def test_real_autogen_agentchat_sdk_execution():
    aa_agents = pytest.importorskip("autogen_agentchat.agents")
    aa_base = pytest.importorskip("autogen_agentchat.base")
    aa_messages = pytest.importorskip("autogen_agentchat.messages")

    class PolicyVerificationAgent(aa_agents.BaseChatAgent):
        def __init__(self):
            super().__init__(name="GAMMA", description="Gamma policy verifier")
            self._policy = GammaPolicy()

        @property
        def produced_message_types(self):
            return (aa_messages.TextMessage,)

        async def on_messages(self, messages, cancellation_token):
            incoming = json.loads(messages[-1].content)
            verdict = self._policy.verify(incoming["content"])
            return aa_base.Response(
                chat_message=aa_messages.TextMessage(
                    content=json.dumps(verdict),
                    source=self.name,
                )
            )

        async def on_reset(self, cancellation_token):
            return None

    adapter = AutoGenAdapter("GAMMA", PolicyVerificationAgent())
    msg = AgentMessage(
        message_id="REAL_AG_1",
        sender_id="ALPHA",
        receiver_id="GAMMA",
        message_type=MessageType.INFORMATION,
        content={"amount": 50000, "currency": "USD"},
        conversation_id="CONV_REAL_AG",
    )
    response = asyncio.run(adapter.execute(msg))
    assert response.sender_id == "GAMMA"
    assert response.message_type == MessageType.ACCEPTANCE
    assert response.content["verified"] is True
    assert response.metadata["framework"] == "AutoGen"
