from typing import List, Protocol

from litmus.core.interfaces.environment import Session
from litmus.core.schemas import Call


class Gateway(Protocol):
    """
    The door between a sandbox and the open sessions. A sandbox reaches a session only by its ticket, and the
    gateway records every call it passes, so a record never takes the sandbox's word for what it did.
    """

    def admit(self, *, trial_id: str, session: Session) -> str:
        """
        Admit a trial's session and return the ticket that names it.
        """
        ...

    def release(self, *, ticket: str) -> List[Call]:
        """
        Close the door to a session and return every call it passed, in order.
        """
        ...
