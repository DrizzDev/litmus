from litmus.core.errors import LitmusError
from litmus.core.interfaces import Store
from litmus.core.schemas import Reading


class ReplyReading:
    """
    Keep a reader's judgment of one trial's reply.
    """

    async def record(self, *, store: Store, reading: Reading) -> None:
        """
        Keep the reading. Raise LitmusError when the job has no record of the trial.
        """

        if reading.trial_id not in {record.id for record in await store.records()}:
            raise LitmusError(code="reading.trial", message=f"the job has no trial {reading.trial_id}")

        await store.read(reading=reading)
