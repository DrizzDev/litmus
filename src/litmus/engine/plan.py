from typing import List

from litmus.core.constants import Variant
from litmus.core.schemas import Cell, Task, TrialRecord


class RunPlan:
    """
    The cells of a run: every task, in both variants, for every model, attempted a set number of times. A cell whose
    record exists is left out, so a rerun never pays twice.
    """

    def cells(
        self, *, effort: str, attempts: int, models: List[str], tasks: List[Task], done: List[TrialRecord]
    ) -> List[Cell]:
        """
        The cells still to run, in a fixed order.
        """

        kept = {record.id for record in done}
        cells = [
            Cell(model=model, effort=effort, attempt=attempt, task_id=task.id, variant=variant)
            for model in models
            for attempt in range(1, attempts + 1)
            for task in tasks
            for variant in Variant
        ]

        return [cell for cell in cells if cell.id not in kept]
