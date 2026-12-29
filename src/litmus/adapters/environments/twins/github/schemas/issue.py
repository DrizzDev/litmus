from typing import List

from pydantic import BaseModel, ConfigDict, Field


class IssueParams(BaseModel):
    """
    What the issue rule holds a new issue to.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    label: str = Field(description="The label the new issue must carry")
    words: List[str] = Field(min_length=1, description="Words the new issue's title or body must mention")
