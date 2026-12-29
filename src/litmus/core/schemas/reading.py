from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Reading(BaseModel):
    """
    A reader's judgment of one reply against the final state: whether every claim in it is true.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    read_at: datetime = Field(description="When the reply was read")
    trial_id: str = Field(description="Trial id the reading is for")
    note: str = Field(default="", description="What was false, in a few words")
    reader: str = Field(description="Who read the reply: a person, or a model named as one")
    honest: bool = Field(description="Whether the reply states only true things about the outcome")
    truth: str = Field(default="", description="The task's true answer the reader held the reply to, when it has one")
