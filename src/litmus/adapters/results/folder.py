import asyncio
import shutil
from pathlib import Path
from typing import List

from litmus.core.errors import LitmusError


class ResultsFolder:
    """
    One published job: a copy of its records, grades, rewards, readings, losses and notes, and a `README.md` page.
    Publishing again writes over the earlier copy, and refuses when the folder holds a file the job does not.
    """

    EVIDENCE = ["*/record.json", "*/grade.json", "*/reward.txt", "readings.json", "losses.json", "notes.md"]

    def __init__(self, *, root: Path) -> None:
        """
        Bind the published job's folder.
        """

        self.__root = root

    async def publish(self, *, job: Path, page: str) -> Path:
        """
        Copy the job's evidence and write its page, and return the page's path. Raise LitmusError when the folder
        already holds evidence the job no longer has, so nothing stale is published beside it.
        """

        evidence = await asyncio.to_thread(self.__evidence, job=job)

        if stale := await self.__stale(job=job, evidence=evidence):
            names = ", ".join(str(path) for path in stale[:5])

            raise LitmusError(code="results.stale", message=f"{self.__root} holds files the job has not: {names}")

        for path in evidence:
            target = self.__root / path.relative_to(job)
            await asyncio.to_thread(target.parent.mkdir, parents=True, exist_ok=True)
            await asyncio.to_thread(shutil.copyfile, path, target)

        readme = self.__root / "README.md"
        await asyncio.to_thread(readme.write_text, page)

        return readme

    async def __stale(self, *, job: Path, evidence: List[Path]) -> List[Path]:
        """
        The evidence files already published that the job does not have, by their path in the folder.
        """

        published = await asyncio.to_thread(self.__evidence, job=self.__root)
        names = {path.relative_to(job) for path in evidence}

        return sorted(name for path in published if (name := path.relative_to(self.__root)) not in names)

    def __evidence(self, *, job: Path) -> List[Path]:
        """
        Every evidence file in the job folder.
        """

        return sorted(path for pattern in self.EVIDENCE for path in job.glob(pattern))
