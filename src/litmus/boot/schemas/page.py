from pydantic import BaseModel, ConfigDict, Field


class PageSettings(BaseModel):
    """
    The results page `litmus publish` writes.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    bar: int = Field(ge=1, default=10, description="Width of a pass-rate bar, in blocks")
    height: int = Field(ge=100, default=260, description="Height of a pass-rate chart, in pixels")
    line: int = Field(ge=8, default=48, description="Most characters on one line of a diagram's note")
    steps: int = Field(ge=1, default=12, description="Most tool calls a trial's sequence diagram draws")
    width: int = Field(ge=8, default=120, description="Most characters of a reply or reason a diagram quotes")
