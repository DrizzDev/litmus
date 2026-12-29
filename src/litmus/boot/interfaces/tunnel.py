from typing import Protocol


class Tunnel(Protocol):
    """
    A public address for the local gateway, so a sandbox in the cloud can reach it.
    """

    async def open(self) -> str:
        """
        Open the tunnel and return its public address.
        """
        ...

    async def close(self) -> None:
        """
        Close the tunnel.
        """
        ...
