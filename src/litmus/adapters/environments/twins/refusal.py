class Refusal(Exception):
    """
    The twin refused a call: the method, the path, the status and what it said.
    """

    def __init__(self, *, path: str, method: str, status: int, message: str) -> None:
        """
        Bind what the twin answered.
        """

        super().__init__(f"{method} {path}: {status} {message}")
        self.path = path
        self.method = method
        self.status = status
        self.message = message
