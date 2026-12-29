from enum import StrEnum


class FailureKind(StrEnum):
    """
    Why a trial could not finish. An infrastructure failure is never the agent's failure.
    """

    BUDGET = "BUDGET"
    PERMANENT = "PERMANENT"
    RETRYABLE = "RETRYABLE"
