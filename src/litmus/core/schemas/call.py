from typing import Dict

from pydantic import BaseModel, ConfigDict, Field, JsonValue


class Call(BaseModel):
    """
    One tool call the agent made, and the text it got back.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    tool: str = Field(description="Tool name")
    result: str = Field(default="", description="Text the tool returned")
    args: Dict[str, JsonValue] = Field(description="Arguments the agent sent")
    error: bool = Field(default=False, description="Whether the answer was marked an error")
