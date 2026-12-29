import asyncio
import json
import tomllib
from datetime import timedelta
from pathlib import Path
from typing import Any, Dict, List

from litmus.core.schemas import Check, Instance, Plant, Script, Task


class HarborCatalog:
    """
    Tasks in Harbor's layout under one folder: `task.toml`, `instruction.md`, `environment/environment.toml`,
    `tests/check.toml`, and the scripts that prove the check in `solution/` and `tests/foils/`. A task's id is its
    path under the folder.
    """

    def __init__(self, *, root: Path) -> None:
        """
        Bind the folder that holds the tasks.
        """

        self.__root = root

    async def tasks(self) -> Dict[str, Task]:
        """
        Every task by id, sorted by id.
        """

        folders = sorted(path.parent for path in await asyncio.to_thread(list, self.__root.glob("**/task.toml")))
        tasks = await asyncio.gather(*[self.__read(folder=folder) for folder in folders])

        return {task.id: task for task in tasks}

    async def scripts(self, *, task: Task) -> List[Script]:
        """
        The task's solution and foils.
        """

        paths = sorted(await asyncio.to_thread(self.__scripted, folder=task.folder))
        texts = await asyncio.gather(*[asyncio.to_thread(path.read_text) for path in paths])

        return [Script.model_validate(json.loads(text)) for text in texts]

    async def __read(self, *, folder: Path) -> Task:
        """
        One task folder as a task.
        """

        metadata, environment, check, prompt = await asyncio.gather(
            self.__toml(path=folder / "task.toml"),
            self.__toml(path=folder / "environment" / "environment.toml"),
            self.__toml(path=folder / "tests" / "check.toml"),
            asyncio.to_thread((folder / "instruction.md").read_text),
        )
        instances = {name: Instance(**entry) for name, entry in environment["instances"].items()}

        return Task(
            folder=folder,
            instances=instances,
            check=Check(**check),
            prompt=prompt.strip(),
            provider=environment["provider"],
            plant=Plant(**environment["plant"]),
            id=folder.relative_to(self.__root).as_posix(),
            limit=timedelta(seconds=metadata["agent"]["timeout_sec"]),
        )

    def __scripted(self, *, folder: Path) -> List[Path]:
        """
        The script files of a task folder: its solutions and its foils.
        """

        return [*folder.glob("solution/*.json"), *folder.glob("tests/foils/*.json")]

    async def __toml(self, *, path: Path) -> Dict[str, Any]:
        """
        One TOML file.
        """

        return tomllib.loads(await asyncio.to_thread(path.read_text))
