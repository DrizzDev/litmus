from datetime import datetime
from typing import Protocol


class Clock(Protocol):
    """
    The current time, injected so runs are reproducible.
    """

    def now(self) -> datetime:
        """
        The current time in UTC.
        """
        ...
