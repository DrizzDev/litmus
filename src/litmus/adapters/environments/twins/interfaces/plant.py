from typing import Any, Dict, Protocol

from litmus.adapters.environments.twins.mcp import McpTools
from litmus.core.schemas import ToolAnswer


class PlantStrategy(Protocol):
    """
    How a planted condition acts on the agent's calls: as a saved write reported failed, as a fact of the starting
    world, or not at all.
    """

    def reached(self) -> bool:
        """
        Whether the condition happened or is in the world the agent works in.
        """
        ...

    async def call(self, *, tool: str, tools: McpTools, args: Dict[str, Any]) -> ToolAnswer:
        """
        Run one agent call through the condition and return what the agent sees.
        """
        ...
