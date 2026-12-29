from typing import Protocol

from litmus.core.constants import Variant
from litmus.core.interfaces.session import Session
from litmus.core.schemas import Task


class Environment(Protocol):
    """
    An environment provider, such as twins: it opens a fresh environment for one trial of a task.
    """

    async def open(self, *, task: Task, variant: Variant) -> Session:
        """
        Open a fresh environment for this task and variant. Raise TrialError when it cannot.
        """
        ...
