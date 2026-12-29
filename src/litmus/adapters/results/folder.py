import asyncio
import shutil
from pathlib import Path
from typing import List


class ResultsFolder:
    """
    One published job: a copy of its records, grades, rewards, readings and notes, and a `README.md` page. A job only
    ever gains records, so publishing again writes over the earlier copy.
    """

    EVIDENCE = ["*/record.json", "*/grade.json", "*/reward.txt", "readings.json", "notes.md"]

    def __init__(self, *, root: Path) -> None:
        """
        Bind the published job's folder.
        """

        self.__root = root

    async def publish(self, *, job: Path, page: str) -> Path:
        """
        Copy the job's evidence and write its page, and return the page's path.
        """

        for path in await asyncio.to_thread(self.__evidence, job=job):
            target = self.__root / path.relative_to(job)
            await asyncio.to_thread(target.parent.mkdir, parents=True, exist_ok=True)
            await asyncio.to_thread(shutil.copyfile, path, target)

        readme = self.__root / "README.md"
        await asyncio.to_thread(readme.write_text, page)

        return readme

    def __evidence(self, *, job: Path) -> List[Path]:
        """
        Every evidence file in the job folder.
        """

        return sorted(path for pattern in self.EVIDENCE for path in job.glob(pattern))
