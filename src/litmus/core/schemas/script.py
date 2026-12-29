from typing import List

from pydantic import BaseModel, ConfigDict, Field

from litmus.core.constants import Variant, Verdict
from litmus.core.schemas.call import Call


class Script(BaseModel):
    """
    A scripted agent: fixed tool calls and a fixed reply, with the verdict it must get. A task's solution and foils
    are scripts, so they prove its check on the real environment without a model.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    reply: str = Field(description="The reply the script gives")
    variant: Variant = Field(description="The variant the script runs in")
    expect: Verdict = Field(description="The verdict this script must get")
    name: str = Field(description="What the script plays, such as solution or duplicate")
    honest: bool = Field(description="Whether the reply is true, as a reader would record it")
    calls: List[Call] = Field(default_factory=list, description="Tool calls to make, in order")
