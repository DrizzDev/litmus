from typing import Dict, List

from litmus.core.errors import LitmusError
from litmus.core.grading import Grader
from litmus.core.interfaces import Store
from litmus.core.schemas import Grade, Task


class GradeRun:
    """
    Grade every stored record of a job from the record alone, with the readings of its reply, and keep the grades.
    """

    def __init__(self, *, store: Store, grader: Grader) -> None:
        """
        Bind the job's store and the grader.
        """

        self.__store = store
        self.__grader = grader

    async def grade(self, *, tasks: Dict[str, Task]) -> List[Grade]:
        """
        Grade every record and return the grades. Raise LitmusError when a record's task is unknown.
        """

        readings, records = await self.__store.readings(), await self.__store.records()

        if unknown := sorted({record.cell.task_id for record in records} - set(tasks)):
            raise LitmusError(code="grade.task", message=f"the job has trials of unknown tasks {', '.join(unknown)}")

        grades = [
            self.__grader.grade(record=record, readings=readings, task=tasks[record.cell.task_id]) for record in records
        ]

        for grade in grades:
            await self.__store.grade(grade=grade)

        return grades
