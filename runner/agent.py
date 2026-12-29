import asyncio
import json
import sys
import time
from typing import Any, Dict

from openai import AsyncOpenAI
from openai.types.shared import ReasoningEffort
from pydantic import TypeAdapter
from pydantic_ai import Agent
from pydantic_ai.exceptions import UsageLimitExceeded
from pydantic_ai.mcp import MCPToolset
from pydantic_ai.models.openai import OpenAIResponsesModel, OpenAIResponsesModelSettings
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.usage import RunUsage, UsageLimits


class AgentRunner:
    """
    The pydantic-ai harness that runs inside the sandbox: a model behind an OpenAI-compatible Responses API, with
    the trial's tools from the gateway over MCP. It prints its reply and tokens as JSON.
    """

    EFFORT = TypeAdapter(ReasoningEffort)

    def __init__(self, *, job: Dict[str, Any]) -> None:
        """
        Bind the job: the model and its effort, the role, the request, the gateway, the ticket and the limits.
        """

        self.__job = job

    async def run(self) -> Dict[str, Any]:
        """
        The run's reply, tokens and duration, and the budget it ran out of, if any.
        """

        job, started = self.__job, time.monotonic()
        client = AsyncOpenAI(
            base_url=job["endpoint"], api_key="added-by-network-rules", max_retries=job["tries"], timeout=job["timeout"]
        )
        model = OpenAIResponsesModel(job["model"], provider=OpenAIProvider(openai_client=client))
        settings = self.__settings(effort=job["effort"])
        tools = MCPToolset(
            job["gateway"],
            read_timeout=job["timeout"],
            tool_error_behavior="failed",
            headers={"x-litmus-ticket": job["ticket"]},
        )
        agent = Agent(model, instructions=job["role"], toolsets=[tools], model_settings=settings)
        usage, limits = RunUsage(), UsageLimits(request_limit=job["turns"])
        end: Dict[str, Any] = {"reply": "", "failures": [], "finished": False}

        try:
            async with asyncio.timeout(job["deadline"]):
                result = await agent.run(job["prompt"], usage=usage, usage_limits=limits)
                end.update(finished=True, reply=result.output)
        except UsageLimitExceeded as exception:
            end["failures"] = [{"kind": "BUDGET", "message": str(exception)}]
        except TimeoutError:
            end["failures"] = [{"kind": "BUDGET", "message": "the agent ran out of time"}]

        return {**end, "usage": self.__usage(usage=usage), "duration": time.monotonic() - started}

    def __settings(self, *, effort: str) -> OpenAIResponsesModelSettings:
        """
        The model settings: the reasoning effort when the job names one, else the model's default.
        """

        match effort:
            case "":
                return OpenAIResponsesModelSettings()
            case _:
                return OpenAIResponsesModelSettings(openai_reasoning_effort=self.EFFORT.validate_python(effort))

    def __usage(self, *, usage: RunUsage) -> Dict[str, int]:
        """
        The run's tokens in the record's shape.
        """

        reasoning = usage.details.get("reasoning_tokens", 0)
        cached = usage.cache_read_tokens

        return {"input": usage.input_tokens, "cached": cached, "output": usage.output_tokens, "reasoning": reasoning}

    @classmethod
    def main(cls) -> int:
        """
        Run the job given as JSON in the first argument and print the run.
        """

        print(json.dumps(asyncio.run(cls(job=json.loads(sys.argv[1])).run())))

        return 0


if __name__ == "__main__":
    sys.exit(AgentRunner.main())
