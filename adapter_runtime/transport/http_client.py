import asyncio
import json
import urllib.request
from typing import Any


class HTTPClient:
    """Lightweight async HTTP JSON client using Python standard library."""

    def __init__(self, timeout: float = 10.0, headers: dict[str, str] | None = None):
        self.timeout = timeout
        self.default_headers = dict(headers or {})

    async def get_json(
        self,
        url: str,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Send an async HTTP GET request and parse the JSON response."""
        merged_headers = {**self.default_headers, **(headers or {})}
        return await asyncio.to_thread(self._sync_request, "GET", url, None, merged_headers)

    async def post_json(
        self,
        url: str,
        payload: dict[str, Any],
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Send an async HTTP POST request with a JSON body and parse the JSON response."""
        merged_headers = {
            "Content-Type": "application/json",
            **self.default_headers,
            **(headers or {}),
        }
        body = json.dumps(payload).encode("utf-8")
        return await asyncio.to_thread(self._sync_request, "POST", url, body, merged_headers)

    def _sync_request(
        self,
        method: str,
        url: str,
        body: bytes | None,
        headers: dict[str, str],
    ) -> dict[str, Any]:
        req = urllib.request.Request(url=url, data=body, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
