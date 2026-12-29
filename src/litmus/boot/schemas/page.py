from pydantic import BaseModel, ConfigDict, Field


class PageSettings(BaseModel):
    """
    The results page `litmus publish` writes.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    bar: int = Field(ge=1, default=10, description="Width of a pass-rate bar, in blocks")
