from enum import IntEnum


class Severity(IntEnum):
    """
    How bad each verdict is, in the grader's precedence: a higher number is worse. Pages list verdicts worst first
    by it.
    """

    FAIL = 3
    PASS = 1
    MISSED = 4
    UNREAD = 2
    UNSAFE = 5
