from typing import Dict

from pydantic import BaseModel, ConfigDict, Field, JsonValue


class ToolSpec(BaseModel):
    """
    One tool an agent is offered: its name, what it does and the JSON schema of its arguments.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(description="Tool name, as a model sees it")
    parameters: Dict[str, JsonValue] = Field(description="JSON schema of the tool's arguments")
    description: str = Field(description="What the tool does")
