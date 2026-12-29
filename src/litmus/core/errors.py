from litmus.core.constants import FailureKind


class LitmusError(Exception):
    """
    Litmus could not do what was asked. The code is a stable dotted name; the message never holds a secret.
    """

    def __init__(self, *, code: str, message: str) -> None:
        """
        Bind the code and what went wrong.
        """

        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class TrialError(LitmusError):
    """
    A trial could not open, run or finish its environment. The kind tells a rerun whether to try again; it is
    never the agent's failure.
    """

    def __init__(self, *, code: str, message: str, kind: FailureKind) -> None:
        """
        Bind the failure kind, the code and what went wrong.
        """

        super().__init__(code=code, message=message)
        self.kind = kind
