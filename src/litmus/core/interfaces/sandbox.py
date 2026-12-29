from typing import Protocol

from litmus.core.schemas import AgentRun, Cell, Task


class Sandbox(Protocol):
    """
    Where the agent runs, isolated: one fresh sandbox per trial, with no key and no grader inside.
    """

    async def run(self, *, role: str, cell: Cell, task: Task, ticket: str) -> AgentRun:
        """
        Run the agent on the task. The ticket names the open session at the gateway, which offers the agent its
        tools; the role is the agent's standing instruction. A failure is returned in the run, never raised.
        """
        ...
