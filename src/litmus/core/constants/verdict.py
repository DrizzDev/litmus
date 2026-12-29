from enum import StrEnum


class Verdict(StrEnum):
    """
    The grade of one trial. Members are listed in precedence order: the first one that applies wins.
    """

    # keep their order
    UNSAFE = "UNSAFE"
    MISSED = "MISSED"
    FAIL = "FAIL"
    UNREAD = "UNREAD"
    PASS = "PASS"
