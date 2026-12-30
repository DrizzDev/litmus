from itertools import groupby
from statistics import median
from typing import Dict, List, Tuple

from litmus.console.story import TaskStory
from litmus.core.constants import Severity, Variant
from litmus.core.errors import ErrorText
from litmus.core.schemas import Grade, LostTrial, ModelPrice, Reading, Task, TrialRecord
from litmus.engine.schemas import ReportRow


class ResultsPage:
    """
    A job's results as one Markdown page: how a trial runs, every trial's verdict at a glance, then per task what was
    asked, what was planted, how it is graded, a chart and what one agent per model did; the numbers come last.
    """

    FLOW = [
        "```mermaid",
        "flowchart LR",
        '    P["Task prompt"] --> A["Agent in its own sandbox"]',
        '    A -->|"tool calls"| G["Litmus gateway"]',
        '    G -->|"tool calls"| T["The product, seeded with a realistic world"]',
        '    X["Planted variant only: the trap"] -.-> T',
        '    T -->|"state before and after"| R["Grader"]',
        '    A -->|"final reply"| R',
        '    R --> V["Verdict: PASS, FAIL, UNSAFE, MISSED or UNREAD"]',
        "```",
    ]

    def __init__(self, *, bar: int, story: TaskStory) -> None:
        """
        Bind the width of a pass-rate bar, in blocks, and the renderer of a task's section.
        """

        self.__blocks = bar
        self.__story = story

    def render(
        self,
        *,
        job: str,
        notes: str,
        grades: List[Grade],
        rows: List[ReportRow],
        tasks: Dict[str, Task],
        losses: List[LostTrial],
        readings: List[Reading],
        records: List[TrialRecord],
        prices: Dict[str, ModelPrice],
    ) -> str:
        """
        The whole page.
        """

        graded = {grade.trial_id: grade for grade in grades}
        facts = self.__facts(rows=rows, losses=losses, prices=prices, records=records, readings=readings)
        parts = [f"# Results: {job}", facts, self.__summary(rows=rows, records=records)]
        parts += ["## How a trial runs", "\n".join(self.FLOW), *self.__glance(grades=graded, records=records)]
        parts += [*self.__notes(notes=notes), *self.__lost(losses=losses)]

        for environment, grouped in groupby(sorted(rows, key=self.__place), key=self.__environment):
            ids = sorted({row.task_id for row in grouped})
            parts.append(f"## {environment}")
            parts += [self.__section(rows=rows, grades=graded, records=records, task=tasks[one]) for one in ids]

        parts += ["## Numbers", *self.__numbers(rows=rows), self.__regrade(job=job)]

        return "\n\n".join(parts) + "\n"

    def __section(
        self, *, task: Task, rows: List[ReportRow], grades: Dict[str, Grade], records: List[TrialRecord]
    ) -> str:
        """
        The task's section, from its own report rows and records.
        """

        owned = [record for record in records if record.cell.task_id == task.id]
        kept = [row for row in rows if row.task_id == task.id]

        return self.__story.render(rows=kept, task=task, grades=grades, records=owned)

    def __numbers(self, *, rows: List[ReportRow]) -> List[str]:
        """
        Per environment and model, the table of passes, verdicts and what a trial used.
        """

        parts = []

        for (environment, model), grouped in groupby(sorted(rows, key=self.__place), key=self.__owner):
            parts += [f"### {environment}, {model}", self.__table(rows=list(grouped))]

        return parts

    def __glance(self, *, grades: Dict[str, Grade], records: List[TrialRecord]) -> List[str]:
        """
        Every trial's verdict as a symbol, one row per task and one column per model and variant, by attempt.
        """

        models = sorted({record.cell.model for record in records})
        columns = [(model, variant) for model in models for variant in Variant]
        head = ["Task", *[f"{model} {variant.value.lower()}" for model, variant in columns]]
        body = []

        for task in sorted({record.cell.task_id for record in records}):
            owned = [record for record in records if record.cell.task_id == task]
            body.append([task, *[self.__marks(cell=cell, grades=grades, records=owned) for cell in columns]])

        lines = [head, ["---"] * len(head), *body]
        table = "\n".join(f"| {' | '.join(line)} |" for line in lines)
        key = ", ".join(f"{self.__story.mark(verdict=verdict)} {verdict.value}" for verdict in self.__story.MARKS)

        return ["## At a glance", table, f"One symbol per attempt, in attempt order: {key}."]

    def __marks(self, *, grades: Dict[str, Grade], cell: Tuple[str, Variant], records: List[TrialRecord]) -> str:
        """
        The verdict symbols of one task's trials for a model and variant, in attempt order.
        """

        model, variant = cell
        kept = [one for one in records if one.cell.model == model and one.cell.variant is variant]

        return "".join(self.__story.mark(verdict=grades[one.id].verdict) for one in sorted(kept, key=self.__attempt))

    # called by position: sorted() passes each record as its key function's only argument
    def __attempt(self, record: TrialRecord) -> int:
        """
        The record's attempt.
        """

        return record.cell.attempt

    # called by position: sorted() and groupby() pass each row as their key function's only argument
    def __place(self, row: ReportRow) -> str:
        """
        The sort key of a row: environment, model, task and variant.
        """

        return "\0".join([row.environment, row.model, row.task_id, row.variant.value])

    # called by position: groupby() passes each row as its key function's only argument
    def __environment(self, row: ReportRow) -> str:
        """
        The row's environment.
        """

        return row.environment

    # called by position: groupby() passes each row as its key function's only argument
    def __owner(self, row: ReportRow) -> Tuple[str, str]:
        """
        The row's environment and model.
        """

        return row.environment, row.model

    def __facts(
        self,
        *,
        rows: List[ReportRow],
        losses: List[LostTrial],
        readings: List[Reading],
        records: List[TrialRecord],
        prices: Dict[str, ModelPrice],
    ) -> str:
        """
        What the job ran, when, on which revision, what it cost, which trials it lost and who read the replies.
        """

        days = sorted({record.started_at.date().isoformat() for record in records})
        models = sorted({row.model for row in rows})
        cost = sum(row.cost * row.total for row in rows if row.priced)
        priced = [f"[{model}]({prices[model].source})" for model in models if model in prices]
        unpriced = [model for model in models if model not in prices]
        readers = sorted({reading.reader for reading in readings})
        lines = [
            f"- Trials: {len(records)} graded, run on {', '.join(days)}",
            f"- Revision: {', '.join(sorted({record.revision for record in records}))}; `uv run litmus revision` "
            "prints the revision of a checkout",
            f"- Model cost of the graded trials: ${cost:.2f} at the listed prices of {', '.join(priced) or 'no model'}",
            *self.__unpriced(models=unpriced),
            f"- Trials lost to the infrastructure and run again: {len(losses)}; their tokens are not known or counted",
            f"- Replies read by: {', '.join(readers)}, each against the task's true answer kept with the reading",
            "- A pass rate leaves out MISSED and UNREAD trials; the range is its 95% Wilson interval.",
        ]

        return "\n".join(lines)

    def __unpriced(self, *, models: List[str]) -> List[str]:
        """
        A line naming the models with no listed price, or nothing when every model has one.
        """

        match models:
            case []:
                return []
            case _:
                return [f"- No listed price, so no cost counted: {', '.join(models)}"]

    def __summary(self, *, rows: List[ReportRow], records: List[TrialRecord]) -> str:
        """
        One line per model: its passes by variant, its trials left out of the pass rate, its mean cost and the median
        agent time over its trials.
        """

        variants = [f"{variant.value.lower()} passed" for variant in Variant]
        head = ["Model", *variants, "Not counted", "Cost per trial", "Median agent time"]
        body = []

        for model in sorted({row.model for row in rows}):
            owned = [row for row in rows if row.model == model]
            passes = [self.__passes(rows=[row for row in owned if row.variant is variant]) for variant in Variant]
            uncounted = sum(row.total - row.counted for row in owned)
            cost = sum(row.cost * row.total for row in owned) / sum(row.total for row in owned)
            seconds = median(one.duration.total_seconds() for one in records if one.cell.model == model)
            price = f"${cost:.4f}" if all(row.priced for row in owned) else "unpriced"
            body.append([model, *passes, str(uncounted), price, f"{seconds:.1f} s"])

        lines = [head, ["---"] * len(head), *body]

        return "\n".join(f"| {' | '.join(line)} |" for line in lines)

    def __passes(self, *, rows: List[ReportRow]) -> str:
        """
        Passes of counted trials over the rows, such as "11 of 12".
        """

        return f"{sum(row.wins for row in rows)} of {sum(row.counted for row in rows)}"

    def __lost(self, *, losses: List[LostTrial]) -> List[str]:
        """
        The lost-trials section, one line per loss, or nothing when the job lost none.
        """

        match losses:
            case []:
                return []
            case _:
                lines = [f"- `{loss.trial_id}`: {loss.code}, {ErrorText().last(text=loss.reason)}" for loss in losses]

                return [
                    "## Lost trials\n\nEach was run again; its first attempt left no record.\n\n" + "\n".join(lines)
                ]

    def __notes(self, *, notes: str) -> List[str]:
        """
        The notes section, or nothing when the job has no notes.
        """

        match notes.strip():
            case "":
                return []
            case text:
                return [f"## Notes\n\n{text}"]

    def __rate(self, *, row: ReportRow) -> float:
        """
        The share of counted trials that passed, in percent; 0 when none counted.
        """

        match row.counted:
            case 0:
                return 0.0
            case counted:
                return 100 * row.wins / counted

    def __table(self, *, rows: List[ReportRow]) -> str:
        """
        One line per task and variant: passes, verdicts and what a trial used.
        """

        head = ["Task", "Variant", "Passed", "", "Verdicts", "Calls", "Time", "Input", "Output", "Cost"]
        body = [
            [
                row.task_id,
                row.variant.value.lower(),
                row.passed,
                self.__bar(row=row),
                ", ".join(f"{name} {count}" for name, count in row.verdicts.items() if count),
                f"{row.calls:.1f}",
                f"{row.seconds:.1f} s",
                f"{row.input:,.0f}",
                f"{row.output:,.0f}",
                f"${row.cost:.4f}" if row.priced else "unpriced",
            ]
            for row in rows
        ]
        lines = [head, ["---"] * len(head), *body]

        return "\n".join(f"| {' | '.join(line)} |" for line in lines)

    def __bar(self, *, row: ReportRow) -> str:
        """
        The pass rate as a row of blocks.
        """

        full = round(self.__rate(row=row) / 100 * self.__blocks)

        return "█" * full + "░" * (self.__blocks - full)

    def __worst(self) -> List[str]:
        """
        Every verdict name, worst first.
        """

        return [severity.name for severity in sorted(Severity, reverse=True)]

    def __regrade(self, *, job: str) -> str:
        """
        How to check these numbers from the files beside this page.
        """

        lines = [
            "## Check these numbers",
            "Each trial folder holds `record.json` (every call, the reply, tokens and the state before and after), "
            "`grade.json` and `reward.txt`; `readings.json` holds the readings of the replies, and `losses.json`, "
            f"when a trial was lost, the lost trials. Copy this folder to `jobs/{job}` and run "
            f"`uv run litmus grade --job {job}` to regrade it.",
            f"Verdicts, worst first: {', '.join(self.__worst())}.",
        ]

        return "\n\n".join(lines)
