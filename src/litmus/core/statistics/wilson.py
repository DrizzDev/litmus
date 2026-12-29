import math
from typing import List

from pydantic import BaseModel, ConfigDict, Field, model_validator


class WilsonInterval(BaseModel):
    """
    The 95% Wilson interval of a pass rate: the range that holds the true rate with 95% confidence.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    total: int = Field(ge=0, description="Trials counted")
    passed: int = Field(ge=0, description="Trials that passed")
    z: float = Field(gt=0, default=1.959964, description="Normal quantile for the confidence level")

    @model_validator(mode="after")
    def __bounded(self) -> "WilsonInterval":
        """
        Refuse more passes than trials.
        """

        if self.passed > self.total:
            raise ValueError(f"statistics.passes: {self.passed} passes of {self.total} trials")

        return self

    @property
    def __low(self) -> float:
        """
        The interval's lower end, from 0 to 1.
        """

        return self.__bounds()[0]

    @property
    def __high(self) -> float:
        """
        The interval's upper end, from 0 to 1.
        """

        return self.__bounds()[1]

    def text(self) -> str:
        """
        The rate in the form "7 of 9 (78%, 95% CI 45–94%)".
        """

        if not self.total:
            return "0 of 0"

        rate = round(100 * self.passed / self.total)

        low, high = round(100 * self.__low), round(100 * self.__high)

        return f"{self.passed} of {self.total} ({rate}%, 95% CI {low}–{high}%)"

    def __bounds(self) -> List[float]:
        """
        The interval's two ends, or the whole range when no trial was counted.
        """

        if not self.total:
            return [0.0, 1.0]

        n, p, z = self.total, self.passed / self.total, self.z
        middle = (p + z * z / (2 * n)) / (1 + z * z / n)
        spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)

        return [max(0.0, middle - spread), min(1.0, middle + spread)]
