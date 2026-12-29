from datetime import UTC, datetime


class SystemClock:
    """
    The machine's clock, in UTC.
    """

    def now(self) -> datetime:
        """
        The current time in UTC.
        """

        return datetime.now(tz=UTC)
