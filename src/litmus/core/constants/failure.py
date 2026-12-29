from enum import StrEnum


class FailureKind(StrEnum):
    """
    Why a trial could not finish. An infrastructure failure is never the agent's failure.
    """

    PERMANENT = "PERMANENT"
    RETRYABLE = "RETRYABLE"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
