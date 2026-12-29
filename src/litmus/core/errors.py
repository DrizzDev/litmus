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


class ErrorText:
    """
    An exception as one line that always names its type, also when its message is empty.
    """

    def describe(self, *, exception: BaseException) -> str:
        """
        The exception's type and message, such as `ReadTimeout: timed out`, or the type alone.
        """

        match str(exception):
            case "":
                return type(exception).__name__
            case message:
                return f"{type(exception).__name__}: {message}"

    def last(self, *, text: str) -> str:
        """
        The last line of a failure's text that holds anything, which names the error, as the last line of a
        traceback does.
        """

        lines = [line.strip() for line in text.splitlines()]
        kept = [line for line in lines if line]

        match kept:
            case [*_, line]:
                return line
            case _:
                return "no reason was given"
