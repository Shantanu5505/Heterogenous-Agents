import inspect
from collections.abc import Callable
from typing import Any

from adapter_runtime.transport.http_client import HTTPClient


class MCPClient:
    """Model Context Protocol (MCP) client for tool invocation and resource reads."""

    def __init__(
        self,
        server_url: str | None = None,
        http_client: HTTPClient | None = None,
    ):
        self.server_url = server_url.rstrip("/") if server_url else None
        self.http_client = http_client or HTTPClient()
        self._local_tools: dict[str, dict[str, Any]] = {}
        self._local_resources: dict[str, Any] = {}
        self._request_counter = 0

    def register_tool(
        self,
        name: str,
        handler: Callable[..., Any],
        description: str = "",
    ) -> None:
        """Register an in-process MCP tool handler."""
        self._local_tools[name] = {
            "name": name,
            "description": description,
            "handler": handler,
        }

    def register_resource(self, uri: str, content: Any) -> None:
        """Register an in-process MCP resource."""
        self._local_resources[uri] = content

    async def list_tools(self) -> list[dict[str, str]]:
        """List available MCP tools (local or remote)."""
        if self.server_url is None:
            return [
                {"name": t["name"], "description": t["description"]}
                for t in self._local_tools.values()
            ]
        response = await self._rpc_call("tools/list", {})
        return response.get("tools", [])

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
    ) -> Any:
        """Invoke an MCP tool by name with keyword arguments."""
        args = arguments or {}
        if self.server_url is None:
            if name not in self._local_tools:
                raise KeyError(f"MCP tool '{name}' is not registered")
            handler = self._local_tools[name]["handler"]
            result = handler(**args)
            if inspect.isawaitable(result):
                result = await result
            return {"tool": name, "result": result}

        return await self._rpc_call("tools/call", {"name": name, "arguments": args})

    async def list_resources(self) -> list[str]:
        """List available MCP resource URIs."""
        if self.server_url is None:
            return list(self._local_resources.keys())
        response = await self._rpc_call("resources/list", {})
        return response.get("resources", [])

    async def read_resource(self, uri: str) -> Any:
        """Read an MCP resource by URI."""
        if self.server_url is None:
            if uri not in self._local_resources:
                raise KeyError(f"MCP resource '{uri}' not found")
            return self._local_resources[uri]
        return await self._rpc_call("resources/read", {"uri": uri})

    async def _rpc_call(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        self._request_counter += 1
        payload = {
            "jsonrpc": "2.0",
            "id": self._request_counter,
            "method": method,
            "params": params,
        }
        response = await self.http_client.post_json(self.server_url, payload)
        if "error" in response:
            raise RuntimeError(f"MCP error: {response['error']}")
        return response.get("result", response)
