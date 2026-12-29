from datetime import timedelta

from pydantic import BaseModel, ConfigDict, Field


class GatewaySettings(BaseModel):
    """
    The MCP gateway between sandboxes and environments, and the tunnel that makes it public.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    port: int = Field(ge=1, default=18100, description="Port the gateway listens on")
    host: str = Field(default="127.0.0.1", description="Address the gateway listens on")
    url: str = Field(default="", description="The gateway's public address; empty opens a tunnel")
    tunnel: timedelta = Field(default=timedelta(minutes=1), description="Time limit for the tunnel to open")
