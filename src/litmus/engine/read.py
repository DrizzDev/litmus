from typing import Dict

from litmus.core.errors import LitmusError
from litmus.core.interfaces import Store
from litmus.core.schemas import Reading, Task, TrialRecord


class ReplyReading:
    """
    Keep a reader's judgment of one trial's reply, with the true answer it was held to.
    """

    async def record(self, *, store: Store, reading: Reading, tasks: Dict[str, Task]) -> Reading:
        """
        Keep the reading with its task's true answer for the trial's variant, and return it. Raise LitmusError when
        the job has no record of the trial or its task is unknown.
        """

        record = await self.__trial(store=store, trial_id=reading.trial_id)

        if (task := tasks.get(record.cell.task_id)) is None:
            raise LitmusError(code="reading.task", message=f"there is no task {record.cell.task_id}")

        held = reading.model_copy(update={"truth": task.check.truth.get(record.cell.variant.value, "")})
        await store.read(reading=held)

        return held

    async def __trial(self, *, store: Store, trial_id: str) -> TrialRecord:
        """
        The job's record of the trial. Raise LitmusError when the job has none.
        """

        for record in await store.records():
            if record.id == trial_id:
                return record

        raise LitmusError(code="reading.trial", message=f"the job has no trial {trial_id}")
