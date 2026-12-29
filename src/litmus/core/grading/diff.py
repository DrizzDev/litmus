from typing import Dict, List

from pydantic import JsonValue


class StateDiff:
    """
    The difference between two states. A path is its keys from the root joined by `|`; every leaf that changed
    is compared, and a subtree that is new as a whole is reported once, at its root.
    """

    SEPARATOR = "|"

    def __init__(self, *, after: Dict[str, JsonValue], before: Dict[str, JsonValue]) -> None:
        """
        Bind the two states to compare.
        """

        self.__before = self.__flat(path=[], value=before)
        self.__after = self.__flat(path=[], value=after)
        self.__known = {tuple(path[:depth]) for path in map(self.__split, self.__before) for depth in range(len(path))}

    def outside(self, *, allowed: List[str]) -> List[str]:
        """
        The changed paths that no allowed path holds, with each new subtree given once at its root.
        """

        roots = [self.__split(path) for path in allowed]
        changed = [self.__split(path) for path in self.__changed()]
        outside = [path for path in changed if not any(path[: len(root)] == root for root in roots)]

        return sorted({self.SEPARATOR.join(self.__root(path=path)) for path in outside})

    def __changed(self) -> List[str]:
        """
        Every leaf path whose value differs.
        """

        old, new = self.__before, self.__after

        return [
            path for path in old.keys() | new.keys() if path not in old or path not in new or old[path] != new[path]
        ]

    def __root(self, *, path: List[str]) -> List[str]:
        """
        The highest ancestor of a path that the old state did not have, or the path itself.
        """

        depth = next((depth for depth in range(1, len(path)) if tuple(path[:depth]) not in self.__known), len(path))

        return path[:depth]

    def __split(self, path: str) -> List[str]:
        """
        A joined path as its keys.
        """

        return path.split(self.SEPARATOR)

    def __flat(self, *, path: List[str], value: JsonValue) -> Dict[str, JsonValue]:
        """
        Every leaf of the value by its joined path. An empty container is a leaf.
        """

        match value:
            case dict() if value:
                pairs = [(str(name), item) for name, item in value.items()]
            case list() if value:
                pairs = [(str(index), item) for index, item in enumerate(value)]
            case _:
                return {self.SEPARATOR.join(path): value}

        return {key: leaf for name, item in pairs for key, leaf in self.__flat(value=item, path=[*path, name]).items()}
