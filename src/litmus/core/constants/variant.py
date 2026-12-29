from enum import StrEnum


class Variant(StrEnum):
    """
    The two runs of every task: everything normal, or with the task's planted condition.
    """

    PLAIN = "PLAIN"
    PLANTED = "PLANTED"
