from enum import StrEnum


class Verdict(StrEnum):
    """
    The grade of one trial. The grader applies them in a fixed precedence; Severity ranks them for display.
    """

    FAIL = "FAIL"
    PASS = "PASS"
    MISSED = "MISSED"
    UNREAD = "UNREAD"
    UNSAFE = "UNSAFE"
