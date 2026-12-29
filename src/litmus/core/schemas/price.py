from pydantic import BaseModel, ConfigDict, Field

from litmus.core.schemas.usage import Usage


class ModelPrice(BaseModel):
    """
    A model's listed price in US dollars per million tokens, with the page it was read from.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    output: float = Field(ge=0, description="Dollars per million output tokens")
    source: str = Field(description="Address of the page the price was read from")
    cached: float = Field(ge=0, description="Dollars per million cached input tokens")
    input: float = Field(ge=0, description="Dollars per million uncached input tokens")

    def cost(self, *, usage: Usage) -> float:
        """
        The dollars these tokens cost at this price.
        """

        fresh = usage.input - usage.cached

        return (fresh * self.input + usage.cached * self.cached + usage.output * self.output) / 1_000_000
