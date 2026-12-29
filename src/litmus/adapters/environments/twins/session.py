import asyncio
from datetime import timedelta
from typing import Any, Dict, List

import httpx
from pydantic import JsonValue

from litmus.adapters.environments.twins.client import TwinsClient
from litmus.adapters.environments.twins.interfaces import PlantStrategy, ProductTrial
from litmus.adapters.environments.twins.mcp import McpTools
from litmus.adapters.environments.twins.refusal import Refusal
from litmus.adapters.environments.twins.world import WorldApi
from litmus.core.constants import FailureKind
from litmus.core.errors import ErrorText, TrialError
from litmus.core.interfaces import EventLog
from litmus.core.schemas import Outcome, ToolAnswer, ToolSpec


class TwinsSession:
    """
    One trial's twin world while the agent works in it. Every call goes to the twin's MCP tools through the plant,
    under the tool's name with its dots as underscores.
    """

    def __init__(
        self,
        *,
        role: str,
        failure: str,
        instance: str,
        mcp: McpTools,
        world: WorldApi,
        events: EventLog,
        pause: timedelta,
        client: TwinsClient,
        trial: ProductTrial,
        plant: PlantStrategy,
        before: Dict[str, Any],
        tools: List[Dict[str, Any]],
    ) -> None:
        """
        Bind the agent's role, the world's tools and the ones offered, the open world, its plant, its starting state,
        the product's failure answer, the event log and the longest wait.
        """

        self.__mcp = mcp
        self.__role = role
        self.__trial = trial
        self.__world = world
        self.__plant = plant
        self.__client = client
        self.__before = before
        self.__events = events
        self.__failure = failure
        self.__instance = instance
        self.__pause = pause
        self.__broken: List[str] = []
        self.__names = {tool["name"].replace(".", "_"): tool["name"] for tool in tools}
        self.__offered = [
            ToolSpec(name=safe, parameters=tool["inputSchema"], description=tool["description"])
            for safe, tool in zip(self.__names, tools, strict=True)
        ]

    def role(self) -> str:
        """
        The agent's standing instruction.
        """

        return self.__role

    def tools(self) -> List[ToolSpec]:
        """
        The tools the agent is offered, under the names a model sees.
        """

        return self.__offered

    async def call(self, *, tool: str, args: Dict[str, JsonValue]) -> ToolAnswer:
        """
        Run one tool call through the plant. A tool the agent was not offered is refused, and a call the twin itself
        fails gets the product's failure answer and marks the trial broken.
        """

        if tool not in self.__names:
            return ToolAnswer(error=True, text=f"unknown tool {tool}")

        try:
            return await self.__plant.call(args=args, tools=self.__mcp, tool=self.__names[tool])
        except (TrialError, httpx.HTTPError) as exception:
            self.__broken.append(f"{tool}: {ErrorText().describe(exception=exception)}")

            return ToolAnswer(error=True, text=self.__failure)

    async def wait(self, *, seconds: float) -> None:
        """
        Let time pass, up to the longest wait the settings allow.
        """

        await asyncio.sleep(min(max(seconds, 0.0), self.__pause.total_seconds()))

    async def finish(self) -> Outcome:
        """
        Read the final state, then remove the world. Raise TrialError when the read fails or the twin failed a call.
        """

        try:
            after = await self.__trial.read()
        except (httpx.HTTPError, Refusal) as exception:
            raise TrialError(
                code="twins.read", kind=FailureKind.RETRYABLE, message=ErrorText().describe(exception=exception)
            ) from exception
        finally:
            await self.abandon()

        if self.__broken:
            raise TrialError(code="twins.call", kind=FailureKind.RETRYABLE, message="; ".join(self.__broken))

        instance = self.__instance

        return Outcome(after={instance: after}, reached=self.__plant.reached(), before={instance: self.__before})

    async def abandon(self) -> None:
        """
        Remove the world without reading it. A world that fails to close is logged; its lease removes it later.
        """

        try:
            await asyncio.shield(self.__client.close(world=self.__world))
        except (TrialError, httpx.HTTPError) as exception:
            self.__events.event(
                name="twins.unclosed",
                facts={"world.id": self.__world.id, "reason": ErrorText().describe(exception=exception)},
            )
