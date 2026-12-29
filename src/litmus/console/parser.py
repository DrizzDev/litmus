import argparse
from typing import List

from litmus.console.constants import Action
from litmus.console.schemas import Command


class CommandParser:
    """
    Parse `litmus <action> [options]` into a command.
    """

    def parse(self, *, arguments: List[str]) -> Command:
        """
        The command the arguments name. Exit with a usage message for bad arguments, as argparse does.
        """

        parser = argparse.ArgumentParser(prog="litmus", description="Run, grade and report agent benchmarks.")
        parser.add_argument("action", choices=[action.value.lower() for action in Action])
        parser.add_argument("--job", default="local", help="job name; records go in <jobs>/<job>")
        parser.add_argument("--task", action="append", default=[], help="a task id; repeat for more; default all")
        parser.add_argument("--model", action="append", default=[], help="a model id; repeat for more")
        parser.add_argument("--effort", default="", help="reasoning effort, such as low")
        parser.add_argument("--attempts", type=int, default=3, help="attempts per task, variant and model")
        parser.add_argument("--trial", default="", help="read: the trial id")
        parser.add_argument("--honest", default="", choices=["", "yes", "no"], help="read: is every claim true")
        parser.add_argument("--note", default="", help="read: what the reply got wrong")
        parser.add_argument("--reader", default="", help="read: who read the reply")
        sent = parser.parse_args(arguments)

        return Command(
            job=sent.job,
            note=sent.note,
            tasks=sent.task,
            trial=sent.trial,
            models=sent.model,
            effort=sent.effort,
            honest=sent.honest,
            reader=sent.reader,
            attempts=sent.attempts,
            action=Action(sent.action.upper()),
        )
