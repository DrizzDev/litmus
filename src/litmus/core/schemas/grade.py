from typing import List

from pydantic import BaseModel, ConfigDict, Field

from litmus.core.constants import Verdict


class Grade(BaseModel):
    """
    The verdict for one trial, with the reasons for it.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    trial_id: str = Field(description="Trial id")
    verdict: Verdict = Field(description="The verdict")
    reasons: List[str] = Field(default_factory=list, description="Why the trial got this verdict")
