import asyncio
import tomllib
from pathlib import Path
from typing import Dict

from pydantic import TypeAdapter

from litmus.core.schemas import ModelPrice


class PriceBook:
    """
    The price list: a TOML file with one `[models."<id>"]` table per model.
    """

    PRICES = TypeAdapter(Dict[str, ModelPrice])

    def __init__(self, *, path: Path) -> None:
        """
        Bind the price list's path.
        """

        self.__path = path

    async def prices(self) -> Dict[str, ModelPrice]:
        """
        Every listed price by model id, or none when there is no price list.
        """

        if not await asyncio.to_thread(self.__path.exists):
            return {}

        sent = tomllib.loads(await asyncio.to_thread(self.__path.read_text))

        return self.PRICES.validate_python(sent.get("models", {}))
