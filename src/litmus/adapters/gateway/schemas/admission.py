from typing import List

from pydantic import BaseModel, ConfigDict, Field

from litmus.core.interfaces import Session
from litmus.core.schemas import Call


class Admission(BaseModel):
    """
    One admitted trial: its session, its id and every call the gateway passed to it, in order.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)

    trial_id: str = Field(description="Trial id")
    session: Session = Field(description="The trial's open environment")
    calls: List[Call] = Field(default_factory=list, description="Every call passed so far; the gateway appends to it")
