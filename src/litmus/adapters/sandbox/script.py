from typing import Dict, override

import httpx
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.exceptions import FastMCPError

from litmus.core.constants import FailureKind
from litmus.core.errors import ErrorText
from litmus.core.interfaces import Sandbox
from litmus.core.schemas import AgentRun, Cell, Script, Task, TrialFailure


class ScriptSandbox(Sandbox):
    """
    A scripted agent: it makes a script's calls through the gateway over MCP, exactly as a model's would arrive,
    and gives the script's reply. It proves a task's solution and foils on the real environment without a model.
    """

    def __init__(self, *, secret: str, gateway: str, scripts: Dict[str, Script]) -> None:
        """
        Bind the gateway's local MCP address and secret, and the script per trial id.
        """

        self.__gateway = gateway
        self.__secret = secret
        self.__scripts = scripts

    @override
    async def run(self, *, role: str, cell: Cell, task: Task, ticket: str) -> AgentRun:
        """
        Make the script's calls in order, then give the script's reply, or a failure when the gateway cannot be
        reached. The gateway records the calls.
        """

        script = self.__scripts[cell.id]
        headers = {"x-litmus-ticket": ticket, "x-litmus-gateway": self.__secret}

        try:
            async with Client(StreamableHttpTransport(self.__gateway, headers=headers)) as client:
                for call in script.calls:
                    await client.call_tool(call.tool, call.args, raise_on_error=False)
        except (FastMCPError, httpx.HTTPError, RuntimeError) as exception:
            return AgentRun(
                failures=[
                    TrialFailure(
                        kind=FailureKind.RETRYABLE, message=f"gateway: {ErrorText().describe(exception=exception)}"
                    )
                ]
            )

        return AgentRun(finished=True, reply=script.reply)
