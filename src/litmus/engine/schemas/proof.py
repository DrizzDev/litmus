from typing import List

from pydantic import BaseModel, ConfigDict, Field

from litmus.core.constants import Verdict


class Proof(BaseModel):
    """
    Whether one script got the verdict it must get.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    task_id: str = Field(description="Task id")
    script: str = Field(description="Script name")
    expect: Verdict = Field(description="The verdict the script must get")
    reasons: List[str] = Field(description="Why the trial got its verdict")
    held: bool = Field(description="Whether the verdict is the expected one")
    verdict: Verdict = Field(description="The verdict it got; FAIL when the trial kept no record")
