
from pydantic import BaseModel, Field


class AgentCard(BaseModel):

    agent_id: str
    institution_name: str
    framework: str

    description: str

    capabilities: list[str] = Field(default_factory=list)

    supported_protocols: list[str] = Field(
        default_factory=list
    )

    endpoint: str | None = None

    version: str = "1.0.0"
