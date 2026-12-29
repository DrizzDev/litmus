from pydantic import BaseModel, ConfigDict, Field


class Note(BaseModel):
    """
    One comment, as the state reader writes it.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    body: str = Field(description="Comment text")
    author: str = Field(description="Login of who wrote it")
