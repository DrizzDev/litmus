from typing import Any, Dict, Protocol


class ProductTrial(Protocol):
    """
    One trial's world of a product: built from its seed, then read back.
    """

    async def build(self) -> None:
        """
        Build the seed's content on the world through the product's API.
        """
        ...

    async def read(self) -> Dict[str, Any]:
        """
        Read the world's state in the product's own stable shape.
        """
        ...
