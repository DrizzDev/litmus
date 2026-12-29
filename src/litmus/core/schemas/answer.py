from pydantic import BaseModel, ConfigDict, Field


class ToolAnswer(BaseModel):
    """
    What one tool call answered: its text, and whether the environment marked it an error.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    text: str = Field(description="The answer's text, exactly as the agent sees it")
    error: bool = Field(default=False, description="Whether the environment marked the answer an error")
