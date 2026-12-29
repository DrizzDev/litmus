from typing import List

from litmus.core.schemas import Task
from litmus.engine.schemas import Proof, ReportRow


class TablePrinter:
    """
    Markdown tables of tasks, results and proofs.
    """

    def tasks(self, *, tasks: List[Task]) -> str:
        """
        One row per task: its id, provider and check rule.
        """

        rows = [[task.id, task.provider, task.check.rule, task.plant.kind.value] for task in tasks]

        return self.__table(rows=rows, head=["Task", "Provider", "Rule", "Plant"])

    def report(self, *, rows: List[ReportRow]) -> str:
        """
        One row per task, variant and model: passes with their interval, verdicts, calls and tokens.
        """

        head = ["Task", "Variant", "Model", "Passed", "Verdicts", "Calls", "Input", "Output"]
        body = [
            [
                row.task_id,
                row.variant.value,
                row.model,
                row.passed,
                ", ".join(f"{name} {count}" for name, count in row.verdicts.items() if count),
                f"{row.calls:.1f}",
                f"{row.input:,.0f}",
                f"{row.output:,.0f}",
            ]
            for row in rows
        ]

        return self.__table(head=head, rows=body)

    def proofs(self, *, proofs: List[Proof]) -> str:
        """
        One row per script: what it must get, what it got, and why.
        """

        body = [
            [
                proof.task_id,
                proof.script,
                proof.expect.value,
                proof.verdict.value,
                "yes" if proof.held else "NO",
                "; ".join(proof.reasons),
            ]
            for proof in proofs
        ]

        return self.__table(rows=body, head=["Task", "Script", "Expected", "Got", "Held", "Reasons"])

    def __table(self, *, head: List[str], rows: List[List[str]]) -> str:
        """
        A Markdown table.
        """

        lines = [head, ["---"] * len(head), *rows]

        return "\n".join(f"| {' | '.join(line)} |" for line in lines)
