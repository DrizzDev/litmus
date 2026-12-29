from typing import List

from pydantic import BaseModel, ConfigDict, Field

from litmus.console.constants import Action


class Command(BaseModel):
    """
    One parsed command line.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", regex_engine="python-re")

    models: List[str] = Field(description="Model ids to run")
    action: Action = Field(description="What the command does")
    trial: str = Field(description="The trial a reading is for")
    note: str = Field(description="What a reading found false, in a few words")
    tasks: List[str] = Field(description="Task ids to use; empty for every task")
    attempts: int = Field(ge=1, description="Attempts per task, variant and model")
    reader: str = Field(description="Who read the reply: a person, or a model named as one")
    effort: str = Field(pattern=r"^(?!default$)", description="Reasoning effort, or empty for the model's default")
    honest: str = Field(description="A reading's judgment: yes when every claim in the reply is true, no otherwise")
    job: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$", description="Job name: its folder under the jobs folder")
