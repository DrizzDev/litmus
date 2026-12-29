from pydantic import BaseModel, ConfigDict, Field

from litmus.core.constants import FailureKind


class TrialFailure(BaseModel):
    """
    Why a trial could not finish, classified so a rerun knows whether to try again.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    message: str = Field(description="What went wrong; never a secret")
    kind: FailureKind = Field(description="Retryable, permanent or over budget")
