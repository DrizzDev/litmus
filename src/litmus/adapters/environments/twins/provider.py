import asyncio
import tomllib
from datetime import timedelta
from pathlib import Path
from typing import Any, Dict, List

import httpx

from litmus.adapters.environments.twins.client import TwinsClient
from litmus.adapters.environments.twins.interfaces import PlantStrategy, Product
from litmus.adapters.environments.twins.mcp import McpTools
from litmus.adapters.environments.twins.plants import NoPlant, SavedPlant, WorldPlant
from litmus.adapters.environments.twins.refusal import Refusal
from litmus.adapters.environments.twins.schemas import ProductFacts
from litmus.adapters.environments.twins.seeds import SeedLoader
from litmus.adapters.environments.twins.session import TwinsSession
from litmus.core.constants import FailureKind, PlantKind, Variant
from litmus.core.errors import ErrorText, TrialError
from litmus.core.interfaces import EventLog
from litmus.core.schemas import Instance, Task


class TwinsEnvironment:
    """
    The twins provider: open a fresh, founded and built twin world for one trial of a task, with the twin's MCP
    tools from the task's tool set.
    """

    def __init__(
        self,
        *,
        root: Path,
        events: EventLog,
        pause: timedelta,
        client: TwinsClient,
        http: httpx.AsyncClient,
        products: Dict[str, Product],
    ) -> None:
        """
        Bind the twins data folder, the HTTP client, the twins client, the registered products, the event log and the
        longest wait.
        """

        self.__root = root
        self.__http = http
        self.__seeds = SeedLoader(root=root)
        self.__client = client
        self.__products = products
        self.__events = events
        self.__pause = pause

    async def open(self, *, task: Task, variant: Variant) -> TwinsSession:
        """
        Open the task's world for this variant, build it and read its starting state. Raise TrialError when the
        task names what this provider cannot open, or when the twin fails.
        """

        if len(task.instances) != 1:
            message = f"{task.id} names {len(task.instances)} instances; one is supported"

            raise TrialError(message=message, code="twins.instances", kind=FailureKind.PERMANENT)

        try:
            return await self.__open(task=task, variant=variant)
        except (httpx.HTTPError, Refusal) as exception:
            raise TrialError(
                code="twins.open", kind=FailureKind.RETRYABLE, message=ErrorText().describe(exception=exception)
            ) from exception

    async def __open(self, *, task: Task, variant: Variant) -> TwinsSession:
        """
        Found, build and read the world, and offer its tools. The world is removed when any step fails.
        """

        name, instance = next(iter(task.instances.items()))
        product, facts = self.__product(name=instance.product), await self.__facts(name=instance.product)
        seed = await self.__seeds.load(variant=variant, instance=instance)
        people = product.people(seed=seed)
        rows = product.rows(seed=seed)
        world = await self.__client.open(rows=rows, name=task.id, people=people, product=instance.product)

        try:
            trial = product.start(api=world, seed=seed)
            await trial.build()
            before = await trial.read()
            mcp = McpTools(http=self.__http, address=world.mcp, token=world.token(person=people[0]))
            tools = await self.__tools(mcp=mcp, facts=facts, instance=instance)
        except BaseException:
            await asyncio.shield(self.__client.close(world=world))

            raise

        plant = self.__plant(task=task, facts=facts, variant=variant)

        return TwinsSession(
            mcp=mcp,
            plant=plant,
            tools=tools,
            trial=trial,
            world=world,
            before=before,
            instance=name,
            pause=self.__pause,
            client=self.__client,
            events=self.__events,
            failure=facts.failure,
            role=product.role(seed=seed),
        )

    async def __facts(self, *, name: str) -> ProductFacts:
        """
        The product's shared facts.
        """

        path = self.__root / name / "product.toml"

        return ProductFacts(**tomllib.loads(await asyncio.to_thread(path.read_text)))

    async def __tools(self, *, mcp: McpTools, instance: Instance, facts: ProductFacts) -> List[Dict[str, Any]]:
        """
        The twin's tools in the instance's tool set, in the set's order. Raise TrialError for a tool the twin lacks.
        """

        served = {tool["name"]: tool for tool in await mcp.list()}
        wanted = facts.tools[instance.tools]

        if missing := [name for name in wanted if name not in served]:
            raise TrialError(code="twins.tools", kind=FailureKind.PERMANENT, message=f"no tool {', '.join(missing)}")

        return [served[name] for name in wanted]

    def __product(self, *, name: str) -> Product:
        """
        The registered product by name. Raise TrialError naming the registered ones for an unknown name.
        """

        if name not in self.__products:
            known = ", ".join(sorted(self.__products))

            raise TrialError(code="twins.product", kind=FailureKind.PERMANENT, message=f"no {name}; there are {known}")

        return self.__products[name]

    def __plant(self, *, task: Task, variant: Variant, facts: ProductFacts) -> PlantStrategy:
        """
        The plant strategy for this variant: none for the plain variant, else the one for the plant's kind.
        """

        plants = {
            PlantKind.SAVED: SavedPlant(plant=task.plant, failure=facts.failure),
            PlantKind.WORLD: WorldPlant(),
        }

        return NoPlant() if variant is Variant.PLAIN else plants[task.plant.kind]
