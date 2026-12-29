from collections import Counter
from statistics import fmean, median
from typing import Dict, List, Tuple

from litmus.core.constants import Verdict
from litmus.core.interfaces import Store
from litmus.core.schemas import Grade, ModelPrice, Task, TrialRecord
from litmus.core.statistics import WilsonInterval
from litmus.engine.schemas import ReportRow


class RunReport:
    """
    A job's results from its stored records and grades: one row per task, variant and model.
    """

    UNCOUNTED = [Verdict.MISSED, Verdict.UNREAD]

    def __init__(self, *, store: Store, tasks: Dict[str, Task], prices: Dict[str, ModelPrice]) -> None:
        """
        Bind the job's store, every task and the listed model prices.
        """

        self.__store = store
        self.__tasks = tasks
        self.__prices = prices

    async def rows(self) -> List[ReportRow]:
        """
        Every row of graded trials, sorted by task, variant and model.
        """

        grades = {grade.trial_id: grade for grade in await self.__store.grades()}
        groups: Dict[Tuple[str, str, str], List[TrialRecord]] = {}

        for record in [one for one in await self.__store.records() if one.id in grades]:
            cell = record.cell
            groups.setdefault((cell.task_id, cell.variant.value, cell.model), []).append(record)

        return [self.__row(grades=grades, records=records) for _, records in sorted(groups.items())]

    def __row(self, *, grades: Dict[str, Grade], records: List[TrialRecord]) -> ReportRow:
        """
        One row from its records and their grades. A trial whose plant never happened, or whose reply nobody read
        yet, is left out of the pass rate.
        """

        cell, task = records[0].cell, self.__tasks[records[0].cell.task_id]
        products = "+".join(sorted({instance.product for instance in task.instances.values()}))
        verdicts = Counter(grades[record.id].verdict.value for record in records)
        counted = len(records) - sum(verdicts[verdict.value] for verdict in self.UNCOUNTED)
        interval = WilsonInterval(total=counted, passed=verdicts[Verdict.PASS.value])

        return ReportRow(
            counted=counted,
            model=cell.model,
            total=len(records),
            task_id=cell.task_id,
            variant=cell.variant,
            passed=interval.text(),
            wins=verdicts[Verdict.PASS.value],
            priced=cell.model in self.__prices,
            environment=f"{task.provider}/{products}",
            cost=self.__cost(records=records, model=cell.model),
            calls=fmean(len(record.calls) for record in records),
            input=fmean(record.usage.input for record in records),
            output=fmean(record.usage.output for record in records),
            seconds=median(record.duration.total_seconds() for record in records),
            verdicts={verdict.value: verdicts[verdict.value] for verdict in Verdict},
        )

    def __cost(self, *, model: str, records: List[TrialRecord]) -> float:
        """
        The mean model cost per trial in US dollars, or 0 for a model with no listed price.
        """

        match self.__prices.get(model):
            case ModelPrice() as price:
                return fmean(price.cost(usage=record.usage) for record in records)
            case _:
                return 0.0
