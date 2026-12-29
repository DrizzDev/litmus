import asyncio
from pathlib import Path
from typing import List

from litmus.core.errors import LitmusError


class UvLock:
    """
    The exact versions `uv.lock` pins for one dependency group, through `uv export`.
    """

    def __init__(self, *, root: Path) -> None:
        """
        Bind the project folder that holds `pyproject.toml` and `uv.lock`.
        """

        self.__root = root

    async def pins(self, *, group: str) -> List[str]:
        """
        Every pinned requirement of the group, such as `httpx==0.28.1`. Raise LitmusError when uv cannot export it.
        """

        flags = ["--frozen", "--no-emit-project", "--no-hashes", "--no-header", "--no-annotate"]
        process = await asyncio.create_subprocess_exec(
            "uv",
            "export",
            "--only-group",
            group,
            *flags,
            cwd=self.__root,
            stderr=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
        )
        output, errors = await process.communicate()

        if process.returncode:
            raise LitmusError(code="lock.export", message=errors.decode().strip())

        return [line.strip() for line in output.decode().splitlines() if line.strip()]
