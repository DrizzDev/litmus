import re
import textwrap
from collections import Counter
from typing import Dict, List

from litmus.core.constants import Severity, Variant, Verdict
from litmus.core.schemas import Grade, Task, TrialRecord
from litmus.engine.schemas import ReportRow


class TaskStory:
    """
    One task's section of a results page: what was asked, the planted condition, how it is graded, a pass-rate chart
    per model and variant, and what one agent per model did in the planted variant.
    """

    SPACES = re.compile(r"\s+")
    LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
    CELL = str.maketrans({"&": "&amp;", "<": "&lt;", "|": "\\|", "\n": "<br>"})
    ENTITIES = str.maketrans({"#": "#35;", ";": "#59;", "%": "#37;", '"': "#quot;", "<": "#lt;", ">": "#gt;"})
    MARKS = {Verdict.PASS: "✅", Verdict.FAIL: "❌", Verdict.UNSAFE: "⛔", Verdict.MISSED: "⚪", Verdict.UNREAD: "…"}

    def __init__(self, *, line: int, steps: int, width: int, height: int) -> None:
        """
        Bind the most characters on one line of a note, the most tool calls a sequence diagram draws, the most
        characters of text a note quotes and the height of a chart in pixels.
        """

        self.__line = line
        self.__steps = steps
        self.__width = width
        self.__height = height

    def render(self, *, task: Task, rows: List[ReportRow], grades: Dict[str, Grade], records: List[TrialRecord]) -> str:
        """
        The task's whole section, from its report rows and its own records.
        """

        models = sorted({record.cell.model for record in records})
        parts = [f"### {task.id}", self.__brief(task=task, records=records), *self.__chart(rows=rows, task=task)]

        for model in models:
            planted = [one for one in records if one.cell.model == model and one.cell.variant is Variant.PLANTED]
            parts += self.__trace(task=task, model=model, grades=grades, records=planted)

        return "\n\n".join(parts)

    def mark(self, *, verdict: Verdict) -> str:
        """
        The verdict's symbol.
        """

        return self.MARKS[verdict]

    def __brief(self, *, task: Task, records: List[TrialRecord]) -> str:
        """
        What the agents were asked, as their records hold it; the planted condition and how a trial is graded, from
        the task at this revision; and the true answers when the task has them.
        """

        prompts = sorted({record.prompt for record in records})
        asked = "<br>".join(f"“{self.__cell(text=prompt)}”" for prompt in prompts)
        truth = task.check.truth.items()
        truths = [f"| **True answer, {name.lower()}** | {self.__cell(text=one)} |" for name, one in truth]
        lines = [
            "| | |",
            "| --- | --- |",
            f"| **Asked** | {asked} |",
            f"| **Planted** | {self.__cell(text=task.plant.description)} |",
            f"| **Passes when** | {self.__cell(text=task.check.description)} |",
            *sorted(truths),
        ]

        return "\n".join(lines)

    def __cell(self, *, text: str) -> str:
        """
        The text as one Markdown table cell can hold it: ampersands, angle brackets and pipes escaped, line breaks as
        HTML breaks.
        """

        return text.strip().translate(self.CELL)

    def __chart(self, *, task: Task, rows: List[ReportRow]) -> List[str]:
        """
        A Mermaid bar chart of the pass rate per model and variant over the trials the rate counts, each bar named
        with its count; nothing when no trial counts.
        """

        kept = [row for row in sorted(rows, key=self.__order) if row.counted]

        match kept:
            case []:
                return []
            case _:
                pass

        labels = [f"{self.__axis(text=row.model)} {row.variant.value.lower()} (n={row.counted})" for row in kept]
        names = ", ".join(f'"{label}"' for label in labels)
        rates = ", ".join(f"{100 * row.wins / row.counted:.0f}" for row in kept)
        lines = [
            "```mermaid",
            "---",
            "config:",
            "  xyChart:",
            f"    height: {self.__height}",
            "---",
            "xychart-beta",
            f'    title "{self.__axis(text=task.id.split("/")[-1])}: pass rate (%)"',
            f"    x-axis [{names}]",
            '    y-axis "pass %" 0 --> 100',
            f"    bar [{rates}]",
            "```",
        ]

        return ["\n".join(lines)]

    # called by position: sorted() passes each row as its key function's only argument
    def __order(self, row: ReportRow) -> str:
        """
        The chart order of a row: by model, then plain before planted.
        """

        return f"{row.model} {list(Variant).index(row.variant)}"

    def __axis(self, *, text: str) -> str:
        """
        The text as a quoted chart label can hold it: double quotes as single quotes.
        """

        return text.replace('"', "'")

    def __trace(self, *, model: str, task: Task, grades: Dict[str, Grade], records: List[TrialRecord]) -> List[str]:
        """
        A Mermaid sequence diagram of the model's typical planted trial, or nothing when it has none.
        """

        match records:
            case []:
                return []
            case _:
                record = self.__typical(grades=grades, records=records)

        product = task.instances[task.check.instance].product
        reply = self.__wrap(text=f"replied: {self.__quote(text=record.reply)}")
        lines = [
            "```mermaid",
            "sequenceDiagram",
            f"    participant A as {self.__escape(text=model)}",
            f"    participant T as {self.__escape(text=product)}",
            *self.__calls(record=record),
            f"    Note over A: {reply}",
            f"    Note over A,T: {self.__wrap(text=self.__verdict(grade=grades[record.id]))}",
            "```",
        ]

        return [f"**{model}, planted, attempt {record.cell.attempt}**", "\n".join(lines)]

    def __typical(self, *, grades: Dict[str, Grade], records: List[TrialRecord]) -> TrialRecord:
        """
        The trial whose verdict the model got most often; on a tie the worse verdict, then the lowest attempt.
        """

        counts = Counter(grades[one.id].verdict for one in records)
        most = max(counts.values())
        verdict = max([one for one in counts if counts[one] == most], key=self.__severity)
        kept = [one for one in records if grades[one.id].verdict is verdict]

        return min(kept, key=self.__attempt)

    # called by position: max() passes each verdict as its key function's only argument
    def __severity(self, verdict: Verdict) -> int:
        """
        How bad the verdict is.
        """

        return Severity[verdict.value]

    # called by position: min() passes each record as its key function's only argument
    def __attempt(self, record: TrialRecord) -> int:
        """
        The record's attempt.
        """

        return record.cell.attempt

    def __calls(self, *, record: TrialRecord) -> List[str]:
        """
        One arrow per tool call and one per answer, up to the step limit, then a note counting the rest.
        """

        lines = []

        for call in record.calls[: self.__steps]:
            lines += [f"    A->>T: {self.__escape(text=call.tool)}", f"    T-->>A: {self.__answer(error=call.error)}"]

        match len(record.calls) - self.__steps:
            case more if more > 0:
                lines.append(f"    Note over A,T: {more} more calls")
            case _:
                pass

        return lines

    def __answer(self, *, error: bool) -> str:
        """
        How the product answered a call: with an error, or not.
        """

        match error:
            case True:
                return "error"
            case False:
                return "ok"

    def __verdict(self, *, grade: Grade) -> str:
        """
        The verdict with its symbol, and its first reason when it has one.
        """

        named = f"{self.mark(verdict=grade.verdict)} {grade.verdict.value}"

        match grade.reasons:
            case [first, *_]:
                return f"{named}: {self.__quote(text=first)}"
            case _:
                return named

    def __wrap(self, *, text: str) -> str:
        """
        The text broken into lines a note can hold, each escaped, joined by Mermaid's line break.
        """

        pieces = textwrap.wrap(text, width=self.__line, break_long_words=False, break_on_hyphens=False)

        return "<br/>".join(self.__escape(text=piece) for piece in pieces)

    def __escape(self, *, text: str) -> str:
        """
        The text with each character that ends or changes a Mermaid label written as its entity code.
        """

        return text.translate(self.ENTITIES)

    def __quote(self, *, text: str) -> str:
        """
        The text's first line, links as their text and single spaces, cut to the width; not yet escaped.
        """

        first = next(iter(text.strip().splitlines()), "")
        words = self.SPACES.sub(" ", self.LINK.sub(r"\1", first)).strip()

        match len(words) > self.__width:
            case True:
                return words[: self.__width].rstrip() + "..."
            case False:
                return words
