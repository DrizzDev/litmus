from enum import StrEnum


class Action(StrEnum):
    """
    What a command does.
    """

    RUN = "RUN"
    READ = "READ"
    GRADE = "GRADE"
    TASKS = "TASKS"
    REPORT = "REPORT"
    VERIFY = "VERIFY"
    PUBLISH = "PUBLISH"
    REVISION = "REVISION"
