from typing import List

from pydantic import BaseModel, ConfigDict, Field


class CommentParams(BaseModel):
    """
    What the comment rule holds a new comment to.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    issue: str = Field(description="Number of the issue the comment belongs on")
    words: List[str] = Field(min_length=1, description="Words the new comment must mention")
