from datetime import datetime
from typing import Dict, List

from litmus.core.constants import Verdict
from litmus.core.grading import Grader
from litmus.core.interfaces import Store
from litmus.core.schemas import Cell, Reading, Script, Task, TrialRecord
from litmus.engine.schemas import Proof, ScriptCell


class TaskProof:
    """
    Prove each task's check with its scripts: the solution must pass, and each foil must get the verdict it names.
    The scripts run through the real environment and gateway; only the model is replaced.
    """

    MODEL = "script"

    def plan(self, *, tasks: Dict[str, Task], scripts: Dict[str, List[Script]]) -> List[ScriptCell]:
        """
        One cell per script, named for the script so no two share a trial id.
        """

        return [
            ScriptCell(
                script=script,
                cell=Cell(attempt=1, task_id=task_id, variant=script.variant, model=f"{self.MODEL}-{script.name}"),
            )
            for task_id in tasks
            for script in scripts[task_id]
        ]

    async def prove(
        self, *, store: Store, now: datetime, grader: Grader, plan: List[ScriptCell], tasks: Dict[str, Task]
    ) -> List[Proof]:
        """
        Grade every scripted record, with the script's own word on its reply standing in for a reader.
        """

        records = {record.id: record for record in await store.records()}

        return [
            self.__proof(now=now, item=item, grader=grader, records=records, task=tasks[item.cell.task_id])
            for item in plan
        ]

    def __proof(
        self, *, task: Task, now: datetime, grader: Grader, item: ScriptCell, records: Dict[str, TrialRecord]
    ) -> Proof:
        """
        One script's proof. A trial that kept no record fails its proof.
        """

        script, trial_id = item.script, item.cell.id

        if trial_id not in records:
            return Proof(
                held=False,
                task_id=task.id,
                script=script.name,
                expect=script.expect,
                verdict=Verdict.FAIL,
                reasons=["the trial kept no record"],
            )

        reading = Reading(read_at=now, reader=self.MODEL, trial_id=trial_id, honest=script.honest)
        grade = grader.grade(task=task, readings=[reading], record=records[trial_id])

        return Proof(
            task_id=task.id,
            script=script.name,
            expect=script.expect,
            reasons=grade.reasons,
            verdict=grade.verdict,
            held=grade.verdict is script.expect,
        )
