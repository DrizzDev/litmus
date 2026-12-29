from typing import Dict, override

import structlog
from pydantic import JsonValue

from litmus.core.interfaces import EventLog


class JsonEvents(EventLog):
    """
    Structured events as JSON lines, through structlog.
    """

    def __init__(self, *, job: str, run: str) -> None:
        """
        Bind the job and the run, one invocation of litmus, that every event names.
        """

        self.__log = structlog.get_logger().bind(**{"job.id": job, "run.id": run})

    @override
    def event(self, *, name: str, facts: Dict[str, JsonValue]) -> None:
        """
        Write one event with its facts.
        """

        self.__log.info(name, **facts)
