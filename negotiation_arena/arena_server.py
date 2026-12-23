import base64
import json
import mimetypes
from pathlib import Path
from typing import Any

import uvicorn

from negotiation_arena.arena_service import NegotiationArenaService

FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"


class NegotiationArenaServer:
    """Isolated ASGI server for the Autonomous Negotiation Arena (no existing files modified)."""

    def __init__(self, service: NegotiationArenaService | None = None):
        self.service = service or NegotiationArenaService(use_gemini=True)

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            return

        method = scope["method"].upper()
        path = scope["path"]

        if method == "GET" and (path == "/" or path.startswith("/static/")):
            await self._serve_static(path, send)
            return

        try:
            body_bytes = await self._read_body(receive)
            payload = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
            status, data = await self.dispatch(method, path, payload)
        except ValueError as exc:
            status, data = 400, {"error": str(exc)}
        except Exception as exc:
            status, data = 500, {"error": str(exc)}

        encoded = json.dumps(data).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": status,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(encoded)).encode("ascii")),
            ],
        })
        await send({"type": "http.response.body", "body": encoded})

    async def dispatch(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        data = payload or {}

        if method == "GET" and path == "/api/arena/status":
            return 200, {
                "status": "ok",
                "project": "HETEROGENEOUS-AGENTS",
                "module": "negotiation_arena",
                "constraints": self.service.constraints,
            }

        if method == "GET" and path == "/api/arena/default-pdfs":
            constraints = self.service.load_default_pdfs()
            return 200, {"constraints": constraints}

        if method == "POST" and path == "/api/arena/upload-pdfs":
            updated: dict[str, Any] = {}
            for agent_id in ("ALPHA", "BETA", "GAMMA"):
                b64 = data.get(agent_id) or data.get(agent_id.lower())
                if b64:
                    pdf_bytes = base64.b64decode(b64)
                    updated[agent_id] = self.service.load_pdf_bytes(agent_id, pdf_bytes)
            if not updated:
                raise ValueError("Provide at least one base64 PDF under ALPHA, BETA, or GAMMA.")
            return 200, {"constraints": self.service.constraints, "updated": list(updated.keys())}

        if method == "POST" and path == "/api/arena/run":
            amount = float(data.get("amount", 30000))
            currency = str(data.get("currency", "USD")).upper()
            max_rounds = int(data.get("max_rounds", 6))
            result = await self.service.run_autonomous_negotiation(
                initial_amount=amount,
                currency=currency,
                max_rounds=max_rounds,
            )
            return 200, result

        return 404, {"error": f"Route not found: {method} {path}"}

    async def _serve_static(self, path: str, send: Any) -> None:
        rel = "index.html" if path == "/" else path.removeprefix("/static/")
        target = (FRONTEND_DIR / rel).resolve()
        if not str(target).startswith(str(FRONTEND_DIR.resolve())) or not target.is_file():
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

    @staticmethod
    async def _read_body(receive: Any) -> bytes:
        chunks: list[bytes] = []
        while True:
            event = await receive()
            chunks.append(event.get("body", b""))
            if not event.get("more_body", False):
                break
        return b"".join(chunks)


app = NegotiationArenaServer()


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8010)
