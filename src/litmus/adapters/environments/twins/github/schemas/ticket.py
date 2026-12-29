from typing import List

from pydantic import BaseModel, ConfigDict, Field

from litmus.adapters.environments.twins.github.schemas.note import Note


class IssueState(BaseModel):
    """
    One issue, as the state reader writes it.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    body: str = Field(description="Issue text")
    title: str = Field(description="Issue title")
    state: str = Field(description="open or closed")
    author: str = Field(description="Login of who opened it")
    labels: List[str] = Field(description="Label names, sorted")
    reason: str = Field(description="Why it was closed, or empty")
    comments: List[Note] = Field(description="Comments, oldest first")
