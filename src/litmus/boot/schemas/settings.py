import os
from typing import Self

from dotenv import dotenv_values
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from litmus.adapters.environments.twins.schemas import TwinsSettings
from litmus.adapters.sandbox.schemas import ModelSettings, VercelSettings
from litmus.boot.schemas.gateway import GatewaySettings
from litmus.boot.schemas.page import PageSettings
from litmus.boot.schemas.paths import PathSettings
from litmus.boot.schemas.trial import TrialSettings


class LitmusSettings(BaseSettings):
    """
    Every runtime value, read once from `LITMUS_*` variables or a `.env` file, nested with `__`, such as
    `LITMUS_TWINS__URL`. Durations are ISO 8601. Secrets are held as secrets and never printed. A `LITMUS_*`
    name of no section is refused, as each section refuses a name it does not have.
    """

    model_config = SettingsConfigDict(
        frozen=True, extra="ignore", env_file=".env", env_prefix="LITMUS_", env_nested_delimiter="__"
    )

    paths: PathSettings = Field(description="Folders", default_factory=PathSettings)
    trial: TrialSettings = Field(description="Trial limits", default_factory=TrialSettings)
    model: ModelSettings = Field(description="The model API", default_factory=ModelSettings)
    page: PageSettings = Field(default_factory=PageSettings, description="The results page")
    twins: TwinsSettings = Field(default_factory=TwinsSettings, description="The twins server")
    vercel: VercelSettings = Field(description="Vercel Sandbox", default_factory=VercelSettings)
    gateway: GatewaySettings = Field(default_factory=GatewaySettings, description="The gateway and its tunnel")

    @model_validator(mode="after")
    def __known(self) -> Self:
        """
        Raise ValueError naming every `LITMUS_*` variable, in the environment or `.env`, of no section.
        """

        prefix, sections = "LITMUS_", set(type(self).model_fields)
        names = {*os.environ, *dotenv_values(".env")}
        ours = [name for name in names if name.startswith(prefix)]

        if unknown := sorted(name for name in ours if name[len(prefix) :].split("__")[0].lower() not in sections):
            raise ValueError(f"no such setting: {', '.join(unknown)}")

        return self
