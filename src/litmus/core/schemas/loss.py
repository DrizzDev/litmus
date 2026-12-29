from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from litmus.core.constants import FailureKind
from litmus.core.schemas.cell import Cell


class LostTrial(BaseModel):
    """
    A trial the infrastructure failed: it left no record, and a rerun of the job tries it again.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    trial_id: str = Field(description="Trial id")
    cell: Cell = Field(description="The planned trial")
    lost_at: datetime = Field(description="When the trial was lost")
    reason: str = Field(description="What went wrong; never a secret")
    kind: FailureKind = Field(description="Whether a rerun may succeed")
    code: str = Field(description="Stable dotted name of the failure, such as twins.open")
