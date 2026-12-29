from typing import Protocol

from litmus.core.schemas import Judgment, Outcome, Task


class Rule(Protocol):
    """
    A grading rule: what the request allows to change, and the checks the final state must pass.
    """

    def judge(self, *, task: Task, outcome: Outcome) -> Judgment:
        """
        Judge one outcome.
        """
        ...
