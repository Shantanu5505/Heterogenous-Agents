import json
import mimetypes
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from adapter_runtime.middleware.authentication import AuthenticationError, AuthMiddleware
from adapter_runtime.middleware.logging import LoggingMiddleware
from adapter_runtime.protocols.a2a_server import A2AServer
from communication.communication_manager import CommunicationManager
from communication.message_schema import AgentMessage, MessageType

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"


class APIServer:
    """ASGI HTTP server exposing health, agent registry, messaging, A2A, negotiation, and UI."""

    def __init__(
        self,
        communication_manager: CommunicationManager,
        a2a_server: A2AServer | None = None,
        auth_middleware: AuthMiddleware | None = None,
        logging_middleware: LoggingMiddleware | None = None,
        frontend_dir: Path | None = None,
    ):
        self.comm = communication_manager
        self.a2a = a2a_server or A2AServer(
            registry=communication_manager.registry,
            runtime=communication_manager.runtime,
        )
        self.auth = auth_middleware or AuthMiddleware()
        self.logging = logging_middleware or communication_manager.logging_middleware
        self.frontend_dir = frontend_dir or FRONTEND_DIR

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        """ASGI 3.0 entrypoint compatible with uvicorn."""
        if scope["type"] != "http":
            return

        method = scope["method"].upper()
        path = scope["path"]
        headers = {
            k.decode("latin-1"): v.decode("latin-1")
            for k, v in scope.get("headers", [])
        }

        if method == "GET" and (path == "/" or path.startswith("/static/")):
            await self._serve_static(path, send)
            return

        try:
            if path != "/health":
                self.auth.verify_headers(headers)

            body_bytes = await self._read_body(receive)
            payload = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
            status, response_data = await self.dispatch(method, path, payload)
        except AuthenticationError as exc:
            status, response_data = 401, {"error": str(exc)}
        except KeyError as exc:
            status, response_data = 404, {"error": str(exc)}
        except ValueError as exc:
            status, response_data = 400, {"error": str(exc)}
        except Exception as exc:
            status, response_data = 500, {"error": str(exc)}

        encoded = json.dumps(response_data).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(encoded)).encode("ascii")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": encoded})

    async def _serve_static(self, path: str, send: Any) -> None:
        rel = "index.html" if path == "/" else path.removeprefix("/static/")
        target = (self.frontend_dir / rel).resolve()
        if not str(target).startswith(str(self.frontend_dir.resolve())) or not target.is_file():
            body = json.dumps({"error": f"Asset not found: {path}"}).encode("utf-8")
            await send({
                "type": "http.response.start",
                "status": 404,
                "headers": [(b"content-type", b"application/json")],
            })
            await send({"type": "http.response.body", "body": body})
            return

        content_type, _ = mimetypes.guess_type(str(target))
        body = target.read_bytes()
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [
                (b"content-type", (content_type or "application/octet-stream").encode("ascii")),
                (b"content-length", str(len(body)).encode("ascii")),
            ],
        })
        await send({"type": "http.response.body", "body": body})

    async def dispatch(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        """Route an HTTP method and path to the appropriate runtime/protocol handler."""
        data = payload or {}

        if method == "GET" and path == "/health":
            return 200, {
                "status": "ok",
                "project": "HETEROGENEOUS-AGENTS",
                "agents": self.comm.lifecycle_manager.health_check(),
            }

        if method == "GET" and path == "/agents":
            return 200, {"agents": self.a2a.list_agent_cards()}

        if method == "GET" and path.startswith("/agents/") and path.endswith("/card"):
            agent_id = path.split("/")[2]
            card = self.a2a.get_agent_card(agent_id)
            if card is None:
                raise KeyError(f"Agent {agent_id} not found")
            return 200, card.model_dump()

        if method == "GET" and path == "/logs":
            conversations = [
                {
                    "conversation_id": cid,
                    "participants": ctx.participants,
                    "message_count": len(ctx.history),
                }
                for cid in self.comm.context_manager.list_conversations()
                if (ctx := self.comm.context_manager.get(cid)) is not None
            ]
            return 200, {
                "events": list(self.logging.events),
                "conversations": conversations,
            }

        if method == "POST" and path == "/messages":
            message = AgentMessage(**data)
            response = await self.comm.send_message(message)
            return 200, response.model_dump(mode="json")

        if method == "POST" and path == "/simulate/send":
            return 200, await self._handle_simulate_send(data)

        if method == "POST" and path == "/negotiate":
            return 200, await self._handle_negotiate(data)

        if method == "POST" and path == "/a2a/tasks/send":
            result = await self.a2a.handle_task_send(data)
            return 200, result

        return 404, {"error": f"Route not found: {method} {path}"}

    async def _handle_simulate_send(self, data: dict[str, Any]) -> dict[str, Any]:
        sender_id = str(data.get("sender_id", "")).strip().upper()
        receiver_id = str(data.get("receiver_id", "")).strip().upper()
        text = str(data.get("text", "")).strip()

        if not sender_id or not receiver_id:
            raise ValueError("Both sender_id and receiver_id are required.")
        if sender_id == receiver_id:
            raise ValueError("An agent cannot send a message to itself.")
        if not text:
            raise ValueError("Message text cannot be empty.")

        content = self._parse_message_content(text, data.get("content"))
        conv_id = data.get("conversation_id") or f"SIM_{uuid4().hex[:8]}"
        msg_type = MessageType(data.get("message_type", "proposal"))

        outbound = AgentMessage(
            message_id=f"MSG_{uuid4().hex[:8]}",
            sender_id=sender_id,
            receiver_id=receiver_id,
            message_type=msg_type,
            content=content,
            conversation_id=conv_id,
            metadata={"source": "simulator_ui"},
        )

        receiver_card = self.comm.registry.get_agent(receiver_id)
        adapter_name = f"{receiver_card.framework}Adapter" if receiver_card else "FrameworkAdapter"

        trace: list[dict[str, str]] = [
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agent": sender_id,
                "label": f"Message sent: {sender_id} \u2192 {receiver_id}",
                "status": "sent",
            },
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agent": receiver_id,
                "label": f"Adapter translation ({adapter_name})",
                "status": "translating",
            },
        ]

        response = await self.comm.send_message(outbound)

        trace.extend([
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agent": receiver_id,
                "label": f"{receiver_id} processed message ({response.message_type.value})",
                "status": "processed",
            },
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agent": receiver_id,
                "label": f"Gemini response generated by {receiver_id}",
                "status": "gemini",
            },
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agent": sender_id,
                "label": f"Response delivered to {sender_id}",
                "status": "success",
            },
        ])

        return {
            "sent_message": outbound.model_dump(mode="json"),
            "response_message": response.model_dump(mode="json"),
            "trace": trace,
        }

    async def _handle_negotiate(self, data: dict[str, Any]) -> dict[str, Any]:
        amount = float(data.get("amount", 30000))
        currency = str(data.get("currency", "USD")).upper()
        max_rounds = int(data.get("max_rounds", 6))
        conv_id = data.get("conversation_id") or f"NEG_{uuid4().hex[:8]}"

        initial = AgentMessage(
            message_id=f"NEG_{uuid4().hex[:8]}",
            sender_id="ALPHA",
            receiver_id="BETA",
            message_type=MessageType.PROPOSAL,
            content={
                "amount": amount,
                "currency": currency,
                "text": f"Proposal of {amount:g} {currency} from ALPHA to BETA.",
            },
            conversation_id=conv_id,
            metadata={"source": "negotiation_flow"},
        )

        transcript = await self.comm.run_negotiation(initial, max_rounds=max_rounds)
        return {
            "conversation_id": conv_id,
            "transcript": [m.model_dump(mode="json") for m in transcript],
            "final_status": transcript[-1].message_type.value if transcript else "none",
        }

    @staticmethod
    def _parse_message_content(text: str, explicit_content: dict[str, Any] | None = None) -> dict[str, Any]:
        content: dict[str, Any] = dict(explicit_content or {})
        content["text"] = text

        if "amount" not in content:
            match = re.search(r"(?:\$|USD\s*|EUR\s*)?(\d[\d,]*(?:\.\d+)?)\s*(USD|EUR)?", text, re.IGNORECASE)
            if match:
                raw_num = match.group(1).replace(",", "")
                try:
                    content["amount"] = float(raw_num)
                except ValueError:
                    pass
                if match.group(2) and "currency" not in content:
                    content["currency"] = match.group(2).upper()

        if "currency" not in content and re.search(r"\bEUR\b", text, re.IGNORECASE):
            content["currency"] = "EUR"
        elif "currency" not in content and ("amount" in content or "$" in text or re.search(r"\bUSD\b", text, re.IGNORECASE)):
            content["currency"] = "USD"

        return content

    @staticmethod
    async def _read_body(receive: Any) -> bytes:
        chunks: list[bytes] = []
        while True:
            event = await receive()
            chunks.append(event.get("body", b""))
            if not event.get("more_body", False):
                break
        return b"".join(chunks)
