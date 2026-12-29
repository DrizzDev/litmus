from typing import Dict, Protocol

from pydantic import JsonValue


class EventLog(Protocol):
    """
    Where the application records what happened, as named events with facts.
    """

    def event(self, *, name: str, facts: Dict[str, JsonValue]) -> None:
        """
        Record one event with its facts, keyed by dotted names such as `trial.id`. Facts never hold a secret.
        """
        ...
