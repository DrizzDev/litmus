import asyncio
from pathlib import Path
from typing import List, override

from pydantic import TypeAdapter

from litmus.core.constants import Verdict
from litmus.core.interfaces import Store
from litmus.core.schemas import Grade, LostTrial, Reading, TrialRecord


class FileStore(Store):
    """
    One job's folder, as in a Harbor job: `<trial>/record.json`, `<trial>/grade.json` and `<trial>/reward.txt` per
    trial, `readings.json` for the readings of replies, `losses.json` for the trials the infrastructure failed and
    `notes.md` for what a reader of the results should know.
    """

    LOSSES = TypeAdapter(List[LostTrial])
    READINGS = TypeAdapter(List[Reading])

    def __init__(self, *, root: Path) -> None:
        """
        Bind the job's folder.
        """

        self.__root = root
        self.__lock = asyncio.Lock()

    @override
    async def save(self, *, record: TrialRecord) -> None:
        """
        Write one record, whole, so a reader never sees half of it.
        """

        await self.__write(text=record.model_dump_json(indent=2), path=self.__root / record.id / "record.json")

    @override
    async def records(self) -> List[TrialRecord]:
        """
        Every record in the job, sorted by trial id.
        """

        texts = await self.__texts(pattern="*/record.json")

        return [TrialRecord.model_validate_json(text) for text in texts]

    @override
    async def grade(self, *, grade: Grade) -> None:
        """
        Write one grade, and Harbor's reward of 1 for a pass and 0 otherwise, beside its record.
        """

        folder, reward = self.__root / grade.trial_id, int(grade.verdict is Verdict.PASS)
        await self.__write(path=folder / "grade.json", text=grade.model_dump_json(indent=2))
        await self.__write(text=f"{reward}\n", path=folder / "reward.txt")

    @override
    async def grades(self) -> List[Grade]:
        """
        Every grade in the job.
        """

        return [Grade.model_validate_json(text) for text in await self.__texts(pattern="*/grade.json")]

    @override
    async def read(self, *, reading: Reading) -> None:
        """
        Keep one reading, in place of the same reader's earlier reading of the same trial.
        """

        async with self.__lock:
            readings = await self.readings()
            kept = [one for one in readings if (one.trial_id, one.reader) != (reading.trial_id, reading.reader)]
            text = self.READINGS.dump_json([*kept, reading], indent=2).decode()
            await self.__write(text=f"{text}\n", path=self.__root / "readings.json")

    @override
    async def lose(self, *, loss: LostTrial) -> None:
        """
        Add one lost trial to `losses.json`.
        """

        async with self.__lock:
            text = self.LOSSES.dump_json([*await self.losses(), loss], indent=2).decode()
            await self.__write(text=f"{text}\n", path=self.__root / "losses.json")

    @override
    async def losses(self) -> List[LostTrial]:
        """
        Every lost trial in the job, or none when no trial was lost.
        """

        texts = await self.__texts(pattern="losses.json")

        return [loss for text in texts for loss in self.LOSSES.validate_json(text)]

    @override
    async def notes(self) -> str:
        """
        The text of `notes.md`, or an empty text when the job has none.
        """

        return "\n".join(await self.__texts(pattern="notes.md"))

    @override
    async def readings(self) -> List[Reading]:
        """
        Every reading in the job, or none when nobody has read a reply yet.
        """

        texts = await self.__texts(pattern="readings.json")

        return [reading for text in texts for reading in self.READINGS.validate_json(text)]

    async def __texts(self, *, pattern: str) -> List[str]:
        """
        The text of every file in the job matching the pattern, in path order.
        """

        paths = sorted(await asyncio.to_thread(list, self.__root.glob(pattern)))

        return list(await asyncio.gather(*[asyncio.to_thread(path.read_text) for path in paths]))

    async def __write(self, *, text: str, path: Path) -> None:
        """
        Write a file through a temporary file and a rename.
        """

        await asyncio.to_thread(path.parent.mkdir, parents=True, exist_ok=True)
        draft = path.with_suffix(".draft")
        await asyncio.to_thread(draft.write_text, text)
        await asyncio.to_thread(draft.replace, path)
