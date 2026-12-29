from typing import Dict, List, Protocol, runtime_checkable

from pydantic import JsonValue

from litmus.core.schemas import Outcome, ToolAnswer, ToolSpec


@runtime_checkable
class Session(Protocol):
    """
    One trial's environment while the agent works in it. The planted condition is applied inside the session.
    Every method raises TrialError when the environment fails.
    """

    def role(self) -> str:
        """
        The agent's standing instruction: who it is and where it works.
        """
        ...

    def tools(self) -> List[ToolSpec]:
        """
        The tools the agent is offered.
        """
        ...

    async def call(self, *, tool: str, args: Dict[str, JsonValue]) -> ToolAnswer:
        """
        Run one tool call and return what the agent sees.
        """
        ...

    async def wait(self, *, seconds: float) -> None:
        """
        Let time pass on the trial's clock.
        """
        ...

    async def finish(self) -> Outcome:
        """
        Read the final state, close the environment and return the outcome.
        """
        ...

    async def abandon(self) -> None:
        """
        Close the environment without reading it, after a trial that could not run.
        """
        ...
