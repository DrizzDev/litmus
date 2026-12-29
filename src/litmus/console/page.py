from itertools import groupby
from statistics import median
from typing import Dict, List

from litmus.core.constants import Severity, Variant
from litmus.core.errors import ErrorText
from litmus.core.schemas import LostTrial, ModelPrice, Reading, TrialRecord
from litmus.engine.schemas import ReportRow


class ResultsPage:
    """
    A job's results as one Markdown page: per environment and model, a pass-rate chart and a table.
    """

    def __init__(self, *, bar: int) -> None:
        """
        Bind the width of a pass-rate bar, in blocks.
        """

        self.__blocks = bar

    def render(
        self,
        *,
        job: str,
        notes: str,
        rows: List[ReportRow],
        losses: List[LostTrial],
        readings: List[Reading],
        records: List[TrialRecord],
        prices: Dict[str, ModelPrice],
    ) -> str:
        """
        The whole page.
        """

        facts = self.__facts(rows=rows, losses=losses, prices=prices, records=records, readings=readings)
        summary = self.__summary(rows=rows, records=records)
        parts = [f"# Results: {job}", facts, summary, *self.__notes(notes=notes), *self.__lost(losses=losses)]

        for environment, grouped in groupby(sorted(rows, key=self.__place), key=self.__environment):
            parts.append(f"## {environment}")

            for model, owned in groupby(grouped, key=self.__model):
                kept = list(owned)
                parts += [f"### {model}", self.__chart(rows=kept, model=model), self.__table(rows=kept)]

        parts.append(self.__regrade(job=job))

        return "\n\n".join(parts) + "\n"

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
    def __model(self, row: ReportRow) -> str:
        """
        The row's model.
        """

        return row.model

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

    def __chart(self, *, model: str, rows: List[ReportRow]) -> str:
        """
        A Mermaid bar chart of the pass rate per task and variant.
        """

        names = ", ".join(f'"{row.task_id.split("/")[-1]} {row.variant.value.lower()}"' for row in rows)
        rates = ", ".join(f"{self.__rate(row=row):.0f}" for row in rows)
        lines = [
            "```mermaid",
            "xychart-beta",
            f'    title "{model}: pass rate (%)"',
            f"    x-axis [{names}]",
            '    y-axis "pass %" 0 --> 100',
            f"    bar [{rates}]",
            "```",
        ]

        return "\n".join(lines)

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
