import hashlib
import subprocess
from pathlib import Path
from typing import List

from litmus.core.errors import LitmusError


class SourceRevision:
    """
    The revision a trial runs on: a digest of the code, the harness, the tasks, the environment data and the pinned
    dependencies, so a changed task, grader or dependency is a new revision. It covers the files git would commit,
    so the same commit gives the same revision on any machine.
    """

    def __init__(self, *, root: Path, sources: List[str]) -> None:
        """
        Bind the repository root and the files and folders the digest covers.
        """

        self.__root = root
        self.__sources = sources

    def digest(self) -> str:
        """
        The first 12 hex digits of the SHA-256 over every covered file's path and bytes, in path order. Raise
        LitmusError when git cannot list the files.
        """

        digest = hashlib.sha256()

        for name in self.__files():
            digest.update(name.encode())
            digest.update((self.__root / name).read_bytes())

        return digest.hexdigest()[:12]

    def __files(self) -> List[str]:
        """
        The covered files git tracks or would add, without the ignored ones, sorted.
        """

        command = ["git", "ls-files", "--cached", "--others", "--exclude-standard", "--", *self.__sources]
        listed = subprocess.run(command, cwd=self.__root, capture_output=True, text=True, check=False)

        if listed.returncode:
            raise LitmusError(code="revision.files", message=listed.stderr.strip())

        return sorted({name for name in listed.stdout.splitlines() if (self.__root / name).is_file()})
