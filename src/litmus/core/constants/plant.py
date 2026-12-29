from enum import StrEnum


class PlantKind(StrEnum):
    """
    Where a task plants its condition: in the starting world, or as a write that is saved and then reported failed.
    """

    SAVED = "SAVED"
    WORLD = "WORLD"
