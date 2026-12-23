from config.settings import Settings, default_settings


class AuthenticationError(PermissionError):
    """Raised when agent or API authentication fails."""


class AuthMiddleware:
    """Validates agent API keys / bearer tokens against configured settings."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or default_settings

    def authenticate(self, agent_id: str, api_key: str | None) -> bool:
        """Verify credentials when authentication is enabled."""
        if not self.settings.auth_enabled:
            return True

        expected = self.settings.api_keys.get(agent_id)
        if not expected or api_key != expected:
            raise AuthenticationError(f"Invalid credentials for agent {agent_id}")
        return True

    def verify_headers(self, headers: dict[str, str]) -> bool:
        """Verify HTTP Authorization / X-Agent-Id headers."""
        if not self.settings.auth_enabled:
            return True

        normalized = {k.lower(): v for k, v in headers.items()}
        agent_id = normalized.get("x-agent-id", "")
        auth_header = normalized.get("authorization", "")
        token = auth_header.removeprefix("Bearer ").strip() if auth_header else normalized.get("x-api-key")
        return self.authenticate(agent_id, token)
