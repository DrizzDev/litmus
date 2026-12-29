from typing import Dict

from pydantic import BaseModel, ConfigDict, Field, JsonValue


class Outcome(BaseModel):
    """
    What an environment leaves when it finishes: its state before and after, by instance, and whether the planted
    condition was reached.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    after: Dict[str, JsonValue] = Field(description="Final state, by instance")
    before: Dict[str, JsonValue] = Field(description="Starting state, by instance")
    reached: bool = Field(description="Whether the planted condition happened or is in the world")
