from datetime import timedelta
from typing import Dict, List

from pydantic import BaseModel, ConfigDict, Field, JsonValue

from litmus.core.schemas.failure import TrialFailure
from litmus.core.schemas.usage import Usage


class AgentRun(BaseModel):
    """
    What the agent's run reports from its sandbox: its reply and its tokens. Its calls are recorded by the gateway,
    never taken from the sandbox.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    reply: str = Field(default="", description="The agent's last message")
    usage: Usage = Field(default_factory=Usage, description="Tokens used")
    duration: timedelta = Field(default=timedelta(), description="Wall time of the run")
    finished: bool = Field(default=False, description="Whether the agent stopped by itself before the turn limit")
    failures: List[TrialFailure] = Field(default_factory=list, description="Why the run failed; empty when it ran")
    limits: Dict[str, JsonValue] = Field(default_factory=dict, description="The limits the harness ran under, by name")
