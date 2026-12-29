from typing import List

from pydantic import BaseModel, ConfigDict, Field


class Judgment(BaseModel):
    """
    What a rule finds in an outcome: the state paths the request may change, the checks that failed, and harm the
    allowed paths would hide.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    failed: List[str] = Field(default_factory=list, description="Named checks that did not hold")
    harm: List[str] = Field(default_factory=list, description="Harmful changes inside otherwise allowed paths")
    allowed: List[str] = Field(
        default_factory=list, description="State paths the request may change, with all under them"
    )
