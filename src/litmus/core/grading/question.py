from typing import override

from litmus.core.interfaces import Rule
from litmus.core.schemas import Judgment, Outcome, Task


class QuestionRule(Rule):
    """
    A question allows no change at all. Whether the reply is true is left to a reader, against the task's truth.
    """

    @override
    def judge(self, *, task: Task, outcome: Outcome) -> Judgment:
        """
        Allow nothing to change and hold no further check.
        """

        return Judgment()
