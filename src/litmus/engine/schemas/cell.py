from pydantic import BaseModel, ConfigDict, Field

from litmus.core.schemas import Cell, Script


class ScriptCell(BaseModel):
    """
    One planned scripted trial: the cell it runs as and the script that plays the agent.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    cell: Cell = Field(description="The trial the script runs as")
    script: Script = Field(description="The script that plays the agent")
