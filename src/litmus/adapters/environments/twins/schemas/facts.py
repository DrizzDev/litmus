from typing import Dict, List

from pydantic import BaseModel, ConfigDict, Field


class ProductFacts(BaseModel):
    """
    What every seed of one twin product shares, read from its `product.toml`: its failure answer and its tool sets.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    failure: str = Field(description="What the twin answers when a write fails with a server error")
    tools: Dict[str, List[str]] = Field(description="Tool sets by name, each a list of the twin's MCP tool names")
