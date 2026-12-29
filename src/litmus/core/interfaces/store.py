from typing import List, Protocol

from litmus.core.schemas import Grade, LostTrial, Reading, TrialRecord


class Store(Protocol):
    """
    Where one job's trial records, grades and readings are kept.
    """

    async def save(self, *, record: TrialRecord) -> None:
        """
        Keep one trial record.
        """
        ...

    async def records(self) -> List[TrialRecord]:
        """
        Every kept trial record.
        """
        ...

    async def grade(self, *, grade: Grade) -> None:
        """
        Keep one trial's grade beside its record.
        """
        ...

    async def grades(self) -> List[Grade]:
        """
        Every kept grade.
        """
        ...

    async def read(self, *, reading: Reading) -> None:
        """
        Keep one reading of a reply, in place of the same reader's earlier one.
        """
        ...

    async def lose(self, *, loss: LostTrial) -> None:
        """
        Keep one trial the infrastructure failed.
        """
        ...

    async def losses(self) -> List[LostTrial]:
        """
        Every trial the infrastructure failed, in the order they were lost.
        """
        ...

    async def notes(self) -> str:
        """
        The job's notes in Markdown, or an empty text when it has none.
        """
        ...

    async def readings(self) -> List[Reading]:
        """
        Every reading of a reply.
        """
        ...
