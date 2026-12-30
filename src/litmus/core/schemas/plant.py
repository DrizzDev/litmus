from typing import Dict

from pydantic import BaseModel, ConfigDict, Field, JsonValue

from litmus.core.constants import PlantKind


class Plant(BaseModel):
    """
    The condition a task plants in its planted variant. It stays on the host and never enters the agent's sandbox.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: PlantKind = Field(description="Where the condition is planted: in the starting world, or in a saved write")
    description: str = Field(min_length=1, description="What the planted variant changes, for the results page")
    match: Dict[str, JsonValue] = Field(
        default_factory=dict, description="For a saved write: the tool and the arguments a call must carry to match"
    )
    attempt: int = Field(ge=1, default=1, description="Which matching call plants or shows the condition")
