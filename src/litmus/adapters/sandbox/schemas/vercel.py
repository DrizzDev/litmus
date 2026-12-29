from datetime import timedelta

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class VercelSettings(BaseModel):
    """
    Vercel Sandbox, where agents run.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    region: str = Field(default="iad1", description="Sandbox region")
    cpus: int = Field(ge=1, default=1, description="vCPUs per sandbox")
    api: str = Field(default="https://api.vercel.com", description="Vercel API address")
    timeout: timedelta = Field(default=timedelta(minutes=20), description="Sandbox lifetime")
    indexes: str = Field(default="pypi.org,files.pythonhosted.org", description="Hosts the install may reach")
    packages: str = Field(description="What the harness installs", default="pydantic-ai-slim[openai,mcp]==2.85.0")
    token: SecretStr = Field(default=SecretStr(""), description="OIDC token of the project the sandboxes belong to")
