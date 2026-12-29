from datetime import timedelta

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class ModelSettings(BaseModel):
    """
    The model API the agent calls.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    tries: int = Field(ge=1, default=6, description="Most tries per model request")
    key: SecretStr = Field(default=SecretStr(""), description="Model API key; never enters a sandbox")
    url: str = Field(default="https://api.openai.com/v1", description="OpenAI-compatible model API address")
    timeout: timedelta = Field(default=timedelta(minutes=5), description="Time limit of one model or tool request")
