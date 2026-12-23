from pydantic import BaseModel, Field


class Settings(BaseModel):
    """Application and runtime configuration for HETEROGENEOUS-AGENTS."""

    app_name: str = "HETEROGENEOUS-AGENTS"
    environment: str = "development"
    host: str = "127.0.0.1"
    port: int = 8000
    default_timeout: float = 30.0
    max_negotiation_rounds: int = 5
    auth_enabled: bool = False
    api_keys: dict[str, str] = Field(
        default_factory=lambda: {
            "ALPHA": "alpha-dev-key",
            "BETA": "beta-dev-key",
            "GAMMA": "gamma-dev-key",
        }
    )
    log_level: str = "INFO"


default_settings = Settings()
