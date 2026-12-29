from datetime import datetime, timedelta
from typing import Dict, List

from pydantic import BaseModel, ConfigDict, Field, JsonValue

from litmus.core.schemas.call import Call
from litmus.core.schemas.cell import Cell
from litmus.core.schemas.failure import TrialFailure
from litmus.core.schemas.outcome import Outcome
from litmus.core.schemas.usage import Usage


class TrialRecord(BaseModel):
    """
    Everything one trial left: the planned cell, what the agent was given, its reply and calls, the tokens and
    the environment's outcome.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(description="Trial id")
    cell: Cell = Field(description="The planned trial")
    usage: Usage = Field(description="Tokens the trial used")
    prompt: str = Field(description="The request the agent got")
    started_at: datetime = Field(description="When the trial started")
    revision: str = Field(description="Litmus revision the trial ran on")
    reply: str = Field(description="The agent's last message to the user")
    duration: timedelta = Field(description="Wall time of the agent's run")
    role: str = Field(description="The standing instruction the agent got")
    outcome: Outcome = Field(description="The environment before and after")
    tools: List[str] = Field(description="Names of the tools the agent was offered, in order")
    limits: Dict[str, JsonValue] = Field(description="The limits the harness ran under, by name")
    calls: List[Call] = Field(description="Every tool call, in order, as the gateway recorded it")
    finished: bool = Field(description="Whether the agent stopped by itself before the turn limit")
    failures: List[TrialFailure] = Field(description="Why the trial could not finish; empty when it ran")
    surface: str = Field(description="SHA-256 of every tool the agent was offered: names, descriptions and schemas")
