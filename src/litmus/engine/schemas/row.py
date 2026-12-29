from typing import Dict

from pydantic import BaseModel, ConfigDict, Field

from litmus.core.constants import Variant


class ReportRow(BaseModel):
    """
    One task, variant and model of a report: how many trials, how they were graded, and what they used.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    model: str = Field(description="Model id")
    task_id: str = Field(description="Task id")
    variant: Variant = Field(description="Plain or planted")
    wins: int = Field(ge=0, description="Trials that passed")
    calls: float = Field(description="Mean tool calls per trial")
    input: float = Field(description="Mean input tokens per trial")
    output: float = Field(description="Mean output tokens per trial")
    verdicts: Dict[str, int] = Field(description="Trials per verdict")
    counted: int = Field(ge=0, description="Trials the pass rate counts")
    passed: str = Field(description="Passes with their 95% Wilson interval")
    priced: bool = Field(description="Whether the model has a listed price")
    total: int = Field(description="Trials graded, the uncounted ones included")
    seconds: float = Field(ge=0, description="Median wall time of the agent's run, in seconds")
    environment: str = Field(description="The task's provider and products, such as twins/github")
    cost: float = Field(ge=0, description="Mean model cost per trial in US dollars; 0 when unpriced")
