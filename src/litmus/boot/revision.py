import hashlib
from pathlib import Path
from typing import List


class SourceRevision:
    """
    The revision a trial runs on: a digest of the code, the harness, the tasks and the environment data, so a
    changed task or grader is a new revision.
    """

    def __init__(self, *, root: Path, folders: List[str]) -> None:
        """
        Bind the repository root and the folders the digest covers.
        """

        self.__root = root
        self.__folders = folders

    def digest(self) -> str:
        """
        The first 12 hex digits of the SHA-256 over every file's path and bytes, in path order.
        """

        files = sorted(
            path
            for folder in self.__folders
            for path in (self.__root / folder).rglob("*")
            if path.is_file() and "__pycache__" not in path.parts
        )
        digest = hashlib.sha256()

        for path in files:
            digest.update(path.relative_to(self.__root).as_posix().encode())
            digest.update(path.read_bytes())

        return digest.hexdigest()[:12]
