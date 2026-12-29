from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from litmus.adapters.environments.twins.schemas import TwinsSettings
from litmus.adapters.sandbox.schemas import ModelSettings, VercelSettings
from litmus.boot.schemas.gateway import GatewaySettings
from litmus.boot.schemas.paths import PathSettings
from litmus.boot.schemas.trial import TrialSettings


class LitmusSettings(BaseSettings):
    """
    Every runtime value, read once from `LITMUS_*` variables or a `.env` file, nested with `__`, such as
    `LITMUS_TWINS__URL`. Durations are ISO 8601. Secrets are held as secrets and never printed.
    """

    model_config = SettingsConfigDict(
        frozen=True, extra="ignore", env_file=".env", env_prefix="LITMUS_", env_nested_delimiter="__"
    )

    paths: PathSettings = Field(description="Folders", default_factory=PathSettings)
    trial: TrialSettings = Field(description="Trial limits", default_factory=TrialSettings)
    model: ModelSettings = Field(description="The model API", default_factory=ModelSettings)
    twins: TwinsSettings = Field(default_factory=TwinsSettings, description="The twins server")
    vercel: VercelSettings = Field(description="Vercel Sandbox", default_factory=VercelSettings)
    gateway: GatewaySettings = Field(default_factory=GatewaySettings, description="The gateway and its tunnel")
