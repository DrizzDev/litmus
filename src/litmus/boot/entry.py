import asyncio
import sys
from pathlib import Path

from litmus.boot.application import Application
from litmus.boot.schemas import LitmusSettings
from litmus.console import CommandParser


class ProcessEntry:
    """
    The `litmus` command: parse the arguments, load the settings and run the command.
    """

    @classmethod
    def main(cls) -> int:
        """
        Run the command line's command and return its exit code.
        """

        command = CommandParser().parse(arguments=sys.argv[1:])
        application = Application(root=Path.cwd(), settings=LitmusSettings())

        return asyncio.run(application.execute(command=command))
