from pydantic import BaseModel, ConfigDict, Field


class Usage(BaseModel):
    """
    The model tokens one trial used, as the provider reported them.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    cached: int = Field(ge=0, default=0, description="Cached input tokens")
    reasoning: int = Field(ge=0, default=0, description="Reasoning tokens")
    input: int = Field(ge=0, default=0, description="Input tokens, cached ones included")
    output: int = Field(ge=0, default=0, description="Output tokens, reasoning included")
