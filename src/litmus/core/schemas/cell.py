from pydantic import BaseModel, ConfigDict, Field

from litmus.core.constants import Variant


class Cell(BaseModel):
    """
    One planned trial: a task, a variant, a model and an attempt number.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", regex_engine="python-re")

    model: str = Field(description="Model id")
    task_id: str = Field(description="Task id")
    variant: Variant = Field(description="Plain or planted")
    attempt: int = Field(ge=1, description="Attempt number, from 1")
    effort: str = Field(
        default="", pattern=r"^(?!default$)", description="Reasoning effort, or empty for the model's default"
    )

    @property
    def id(self) -> str:
        """
        The trial id, safe as a folder name: task, variant, model, effort and attempt joined by `--`, with every `/`
        as a dot.
        """

        parts = [self.task_id, self.variant.value.lower(), self.model, self.__effort(), str(self.attempt)]

        return "--".join(part.replace("/", ".") for part in parts)

    def __effort(self) -> str:
        """
        The effort as the id names it: `default` when the model's own is used.
        """

        match self.effort:
            case "":
                return "default"
            case effort:
                return effort
