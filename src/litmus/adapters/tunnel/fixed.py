class FixedAddress:
    """
    A gateway that already has a public address: nothing to open or close.
    """

    def __init__(self, *, url: str) -> None:
        """
        Bind the address.
        """

        self.__url = url

    async def open(self) -> str:
        """
        The address.
        """

        return self.__url

    async def close(self) -> None:
        """
        Nothing to close.
        """
