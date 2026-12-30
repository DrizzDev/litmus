from typing import Dict

from pydantic import BaseModel, ConfigDict, Field, JsonValue


class Check(BaseModel):
    """
    How a task is graded: a rule from the rule registry, the instance it reads, its parameters and the true answer
    per variant for a reader.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    instance: str = Field(description="The instance whose state the rule reads")
    rule: str = Field(description="Rule name, such as question or twins.github.issue")
    description: str = Field(min_length=1, description="What a passing trial must do, for the results page")
    truth: Dict[str, str] = Field(default_factory=dict, description="The true outcome per variant, for a reader")
    params: Dict[str, JsonValue] = Field(default_factory=dict, description="Facts the rule holds the final state to")
