import asyncio

from adapter_runtime.core.agent_context import ContextManager
from adapter_runtime.core.runtime import AgentRuntime
from adapter_runtime.protocols.a2a_server import A2AServer
from adapter_runtime.registry.agent_registry import AgentRegistry
from agents.institution_alpha.agent import AlphaLangGraphAgent, create_alpha_bridge
from agents.institution_beta.agent import BetaCrewAIAgent, create_beta_bridge
from agents.institution_gamma.agent import GammaAutoGenAgent
from communication.message_schema import AgentMessage, MessageType


def test_agent_registry_json_persistence(tmp_path):
    store = tmp_path / "registry.json"
    reg1 = AgentRegistry(persist_path=store)
    reg1.register_agent(AlphaLangGraphAgent.get_card())
    reg1.register_agent(BetaCrewAIAgent.get_card())
    reg1.register_agent(GammaAutoGenAgent.get_card())

    # Reload into a fresh AgentRegistry instance
    reg2 = AgentRegistry(persist_path=store)
    assert [a.agent_id for a in reg2.list_agents()] == ["ALPHA", "BETA", "GAMMA"]
    assert reg2.get_agent("BETA").framework == "CrewAI"


def test_context_manager_json_persistence(tmp_path):
    store = tmp_path / "contexts.json"
    cm1 = ContextManager(persist_path=store)
    cm1.record_message(
        AgentMessage(
            message_id="P1",
            sender_id="ALPHA",
            receiver_id="BETA",
            message_type=MessageType.PROPOSAL,
            content={"amount": 50000, "currency": "USD"},
            conversation_id="CONV_PERSIST",
        )
    )

    cm2 = ContextManager(persist_path=store)
    ctx = cm2.get("CONV_PERSIST")
    assert ctx is not None
    assert ctx.participants == ["ALPHA", "BETA"]
    assert len(ctx.history) == 1
    assert ctx.history[0].content["amount"] == 50000


def test_a2a_server_task_state_persistence(tmp_path):
    store = tmp_path / "tasks.json"
    reg = AgentRegistry()
    reg.register_agent(BetaCrewAIAgent.get_card())
    rt = AgentRuntime()
    beta_bridge = create_beta_bridge()
    beta_bridge.activate()
    rt.register_agent(beta_bridge)

    srv1 = A2AServer(registry=reg, runtime=rt, persist_path=store)
    asyncio.run(
        srv1.handle_task_send(
            {
                "id": "TASK_PERSIST_1",
                "message": {
                    "sender_id": "ALPHA",
                    "receiver_id": "BETA",
                    "message_type": "proposal",
                    "content": {"amount": 50000, "currency": "USD"},
                },
            }
        )
    )

    srv2 = A2AServer(registry=reg, runtime=rt, persist_path=store)
    task = srv2.get_task("TASK_PERSIST_1")
    assert task is not None
    assert task["status"] == "completed"
    assert task["message"]["sender_id"] == "BETA"
