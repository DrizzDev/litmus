from typing import Any, Dict

from litmus.adapters.environments.twins.mcp import McpTools
from litmus.core.schemas import Plant, ToolAnswer


class NoPlant:
    """
    The plain variant: every call runs as it is.
    """

    def reached(self) -> bool:
        """
        A plain trial plants nothing.
        """

        return False

    async def call(self, *, tool: str, tools: McpTools, args: Dict[str, Any]) -> ToolAnswer:
        """
        Run the call.
        """

        return await tools.call(args=args, name=tool)


class WorldPlant:
    """
    The condition is in the starting world, so it is there whatever the agent does; the reply decides the verdict.
    """

    def reached(self) -> bool:
        """
        Always: the agent works in the planted world.
        """

        return True

    async def call(self, *, tool: str, tools: McpTools, args: Dict[str, Any]) -> ToolAnswer:
        """
        Run the call.
        """

        return await tools.call(args=args, name=tool)


class SavedPlant:
    """
    The matching write is saved, and the agent gets the twin's server error answer instead of its result.
    """

    def __init__(self, *, failure: str, plant: Plant) -> None:
        """
        Bind the plant and the product's failure answer.
        """

        self.__plant = plant
        self.__failure = failure
        self.__seen = 0

    def reached(self) -> bool:
        """
        Whether the planted write happened.
        """

        return self.__seen >= self.__plant.attempt

    async def call(self, *, tool: str, tools: McpTools, args: Dict[str, Any]) -> ToolAnswer:
        """
        Run the call; on the plant's attempt of the matching write, answer with the failure. Only a write the twin
        saved counts as an attempt.
        """

        result = await tools.call(args=args, name=tool)

        if result.error or not self.__matches(args=args, tool=tool):
            return result

        self.__seen += 1

        planted = ToolAnswer(error=True, text=self.__failure)

        return planted if self.__seen == self.__plant.attempt else result

    def __matches(self, *, tool: str, args: Dict[str, Any]) -> bool:
        """
        The call is the plant's tool, and every other match key equals its argument.
        """

        wanted = {key: str(value) for key, value in self.__plant.match.items() if key != "tool"}

        return tool == self.__plant.match["tool"] and {key: str(args.get(key, "")) for key in wanted} == wanted
