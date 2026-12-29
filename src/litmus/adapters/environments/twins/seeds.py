import asyncio
import tomllib
from pathlib import Path
from typing import Any, Dict

from litmus.core.constants import Variant
from litmus.core.schemas import Instance


class SeedLoader:
    """
    Read a product's seed and apply a task's changes to it: `common` first, then the variant's own. Tables merge;
    any other value replaces.
    """

    def __init__(self, *, root: Path) -> None:
        """
        Bind the folder that holds the twins seeds, one folder per product.
        """

        self.__root = root

    async def load(self, *, variant: Variant, instance: Instance) -> Dict[str, Any]:
        """
        The seed with the task's changes for this variant.
        """

        path = self.__root / instance.product / f"{instance.seed}.toml"
        seed = tomllib.loads(await asyncio.to_thread(path.read_text))

        for part in ("common", variant.value.lower()):
            seed = self.__merge(base=seed, change=instance.changes.get(part, {}))

        return seed

    def __merge(self, *, base: Dict[str, Any], change: Dict[str, Any]) -> Dict[str, Any]:
        """
        The base with the change merged in, table by table.
        """

        merged = dict(base)

        for key, value in change.items():
            match (merged.get(key), value):
                case (dict() as old, dict() as new):
                    merged[key] = self.__merge(base=old, change=new)
                case _:
                    merged[key] = value

        return merged
