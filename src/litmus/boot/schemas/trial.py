from datetime import timedelta

from pydantic import BaseModel, ConfigDict, Field


class TrialSettings(BaseModel):
    """
    Limits of one trial.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    width: int = Field(ge=1, default=3, description="Trials in flight at once")
    turns: int = Field(ge=1, default=40, description="Most model requests per trial")
    pause: timedelta = Field(default=timedelta(seconds=10), description="Longest single wait an agent may ask for")
    grace: timedelta = Field(default=timedelta(minutes=2), description="Time past a task's limit before a run is cut")
