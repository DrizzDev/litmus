from typing import Dict

from pydantic import BaseModel, ConfigDict, Field, JsonValue


class Instance(BaseModel):
    """
    One product a task's environment holds, such as GitHub, with the seed it starts from and the task's changes.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    product: str = Field(description="Product name, such as github")
    tools: str = Field(description="The product's tool set the agent is offered")
    seed: str = Field(description="Seed name, read from environments/<provider>/<product>/<seed>.toml")
    changes: Dict[str, Dict[str, JsonValue]] = Field(
        default_factory=dict, description="Changes merged into the seed: common, plain and planted"
    )
