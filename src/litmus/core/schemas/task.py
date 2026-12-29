from datetime import timedelta
from pathlib import Path
from typing import Dict

from pydantic import BaseModel, ConfigDict, Field

from litmus.core.schemas.check import Check
from litmus.core.schemas.instance import Instance
from litmus.core.schemas.plant import Plant


class Task(BaseModel):
    """
    One task in Harbor's layout: the request, the environment it runs in, its planted condition and its check.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    folder: Path = Field(description="Folder the task was read from")
    provider: str = Field(description="Environment provider, such as twins")
    plant: Plant = Field(description="The condition the planted variant adds")
    prompt: str = Field(description="The request, exactly as the agent sees it")
    limit: timedelta = Field(description="The agent's time limit, from task.toml")
    check: Check = Field(description="How the final state and the reply are graded")
    id: str = Field(description="The task's path under tasks/, such as twins/github/checks/missing")
    instances: Dict[str, Instance] = Field(description="The products the environment holds, by instance name")
