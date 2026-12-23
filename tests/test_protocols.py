import asyncio
import json

from adapter_runtime.middleware.authentication import AuthMiddleware
from adapter_runtime.protocols.a2a_client import A2AClient
from adapter_runtime.protocols.a2a_server import A2AServer
from adapter_runtime.protocols.mcp_client import MCPClient
from adapter_runtime.transport.api_server import APIServer
from agents.institution_alpha.agent import AlphaLangGraphAgent, create_alpha_bridge
from agents.institution_beta.agent import BetaCrewAIAgent, create_beta_bridge
from agents.institution_gamma.agent import GammaAutoGenAgent, create_gamma_bridge
from communication.communication_manager import CommunicationManager
from communication.message_schema import AgentMessage, MessageType
from config.settings import Settings


def _setup_comm() -> CommunicationManager:
    comm = CommunicationManager()
    comm.register_agent(AlphaLangGraphAgent.get_card(), create_alpha_bridge())
    comm.register_agent(BetaCrewAIAgent.get_card(), create_beta_bridge())
    comm.register_agent(GammaAutoGenAgent.get_card(), create_gamma_bridge())
    return comm


def test_a2a_client_and_server_roundtrip():
    comm = _setup_comm()
    a2a_server = A2AServer(registry=comm.registry, runtime=comm.runtime)
    a2a_client = A2AClient(server=a2a_server)

    card = asyncio.run(a2a_client.discover_agent("BETA"))
    assert card is not None
    assert card.framework == "CrewAI"
    assert "A2A" in card.supported_protocols

    msg = AgentMessage(
        message_id="A2A_1",
        sender_id="ALPHA",
        receiver_id="BETA",
        message_type=MessageType.PROPOSAL,
        content={"amount": 55000, "currency": "USD"},
        conversation_id="CONV_A2A",
    )
    reply = asyncio.run(a2a_client.send_message(msg, task_id="TASK_001"))
    assert reply.sender_id == "BETA"
    assert reply.message_type == MessageType.ACCEPTANCE

    task_record = a2a_server.get_task("TASK_001")
    assert task_record is not None
    assert task_record["status"] == "completed"


def test_mcp_client_tools_and_resources():
    mcp = MCPClient()
    mcp.register_tool(
        "verify_currency",
        lambda currency: currency in {"USD", "EUR"},
        description="Check if currency is supported",
    )
    mcp.register_resource("policy://beta/limits", {"min": 40000, "max": 80000})

    tools = asyncio.run(mcp.list_tools())
    assert len(tools) == 1
    assert tools[0]["name"] == "verify_currency"

    call_res = asyncio.run(mcp.call_tool("verify_currency", {"currency": "USD"}))
    assert call_res["result"] is True

    resources = asyncio.run(mcp.list_resources())
    assert "policy://beta/limits" in resources

    limits = asyncio.run(mcp.read_resource("policy://beta/limits"))
    assert limits["min"] == 40000


def test_api_server_asgi_and_auth():
    comm = _setup_comm()
    settings = Settings(auth_enabled=True, api_keys={"ALPHA": "secret-alpha"})
    api = APIServer(comm, auth_middleware=AuthMiddleware(settings))

    async def call_asgi(method: str, path: str, body: dict | None = None, headers: list | None = None):
        raw_body = json.dumps(body).encode("utf-8") if body is not None else b""
        sent_events = []
        body_sent = False

        async def receive():
            nonlocal body_sent
            if not body_sent:
                body_sent = True
                return {"type": "http.request", "body": raw_body, "more_body": False}
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(event):
            sent_events.append(event)

        scope = {
            "type": "http",
            "method": method,
            "path": path,
            "headers": headers or [],
        }
        await api(scope, receive, send)
        status = sent_events[0]["status"]
        resp_body = json.loads(sent_events[1]["body"].decode("utf-8"))
        return status, resp_body

    # Health is open
    status, data = asyncio.run(call_asgi("GET", "/health"))
    assert status == 200
    assert data["status"] == "ok"

    # Protected endpoint rejects missing auth
    status, _ = asyncio.run(call_asgi("GET", "/agents"))
    assert status == 401

    # Protected endpoint succeeds with valid credentials
    auth_headers = [
        (b"x-agent-id", b"ALPHA"),
        (b"authorization", b"Bearer secret-alpha"),
    ]
    status, agents_data = asyncio.run(call_asgi("GET", "/agents", headers=auth_headers))
    assert status == 200
    assert len(agents_data["agents"]) == 3
