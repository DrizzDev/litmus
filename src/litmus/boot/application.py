import secrets
import sys
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator, Awaitable, Callable, Dict, List

import httpx
import structlog
from pydantic import SecretStr

from litmus.adapters.clock import SystemClock
from litmus.adapters.environments.twins import TwinsClient, TwinsEnvironment
from litmus.adapters.environments.twins.github import CommentRule, GitHubProduct, IssueRule
from litmus.adapters.events import JsonEvents
from litmus.adapters.gateway import GatewayServer
from litmus.adapters.prices import PriceBook
from litmus.adapters.results import ResultsFolder
from litmus.adapters.sandbox import ScriptSandbox, UvLock, VercelSandbox
from litmus.adapters.store import FileStore
from litmus.adapters.tasks import HarborCatalog
from litmus.adapters.tunnel import CloudflaredTunnel, FixedAddress
from litmus.boot.interfaces import Tunnel
from litmus.boot.revision import SourceRevision
from litmus.boot.schemas import LitmusSettings
from litmus.console import ResultsPage, TablePrinter, TaskStory
from litmus.console.constants import Action
from litmus.console.schemas import Command
from litmus.core.errors import LitmusError
from litmus.core.grading import Grader, QuestionRule
from litmus.core.interfaces import Environment, Rule, Sandbox, Store
from litmus.core.schemas import Reading, Task, TrialRecord
from litmus.engine import GradeRun, ReplyReading, RunPlan, RunReport, TaskProof, TrialRun
from litmus.engine.schemas import ReportRow


class Application:
    """
    The composition root: build the adapters once per process, wire them into the use cases, and run one command.
    """

    SOURCES = ["src", "runner", "tasks", "environments", "pyproject.toml", "uv.lock"]

    def __init__(self, *, root: Path, settings: LitmusSettings) -> None:
        """
        Bind the settings and the repository root.
        """

        self.__settings = settings
        self.__root = root
        self.__printer = TablePrinter()
        self.__revision = SourceRevision(root=root, sources=self.SOURCES).digest()
        self.__invocation = uuid.uuid4().hex
        structlog.configure(
            logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
            processors=[structlog.processors.TimeStamper(fmt="iso"), structlog.processors.JSONRenderer()],
        )

    async def execute(self, *, command: Command) -> int:
        """
        Run the command and return the process exit code.
        """

        actions: Dict[Action, Callable[[Command], Awaitable[int]]] = {
            Action.RUN: self.__run,
            Action.READ: self.__read,
            Action.PUBLISH: self.__publish,
            Action.REVISION: self.__digest,
            Action.GRADE: self.__grade,
            Action.TASKS: self.__tasks,
            Action.REPORT: self.__report,
            Action.VERIFY: self.__verify,
        }

        return await actions[command.action](command)

    async def __digest(self, command: Command) -> int:
        """
        Print the revision of the code checked out here, then the revisions the job's records ran on.
        """

        records = await self.__store(job=command.job).records()
        print(f"checkout: {self.__revision}")

        for revision in sorted({record.revision for record in records}):
            print(f"job {command.job}: {revision}")

        return 0

    async def __tasks(self, command: Command) -> int:
        """
        Print every chosen task.
        """

        print(self.__printer.tasks(tasks=list((await self.__chosen(command=command)).values())))

        return 0

    async def __run(self, command: Command) -> int:
        """
        Run the chosen tasks for every model in Vercel Sandbox, then grade and report the job.
        """

        settings = self.__settings
        needed = {
            "--model": ",".join(command.models),
            "LITMUS_TWINS__URL": settings.twins.url,
            "LITMUS_TWINS__KEY": settings.twins.key.get_secret_value(),
            "LITMUS_MODEL__KEY": settings.model.key.get_secret_value(),
            "LITMUS_VERCEL__TOKEN": settings.vercel.token.get_secret_value(),
        }
        self.__require(values=needed)
        tasks, store = await self.__chosen(command=command), self.__store(job=command.job)
        plan = RunPlan().cells(
            effort=command.effort,
            models=command.models,
            attempts=command.attempts,
            tasks=list(tasks.values()),
            done=await self.__current(store=store, job=command.job),
        )

        timeout = settings.twins.timeout.total_seconds()

        async with httpx.AsyncClient(timeout=timeout) as http, self.__gateway(job=command.job) as gateway:
            tunnel = self.__tunnel(http=http)

            try:
                sandbox = await self.__vercel(http=http, gateway=gateway, address=await tunnel.open())
                trials = self.__trials(http=http, store=store, gateway=gateway, job=command.job, sandbox=sandbox)
                await trials.run(cells=plan, tasks=tasks)
            except LitmusError as exception:
                raise SystemExit(f"litmus: {exception}") from exception
            finally:
                await tunnel.close()

        return await self.__grade(command)

    async def __vercel(self, *, address: str, gateway: GatewayServer, http: httpx.AsyncClient) -> VercelSandbox:
        """
        Vercel Sandbox, running the harness, with the versions uv.lock pins, against the gateway's public address.
        """

        settings = self.__settings

        return VercelSandbox(
            http=http,
            model=settings.model,
            vercel=settings.vercel,
            gateway=f"{address}/mcp",
            turns=settings.trial.turns,
            secret=SecretStr(gateway.secret),
            agent=self.__root / "runner" / "agent.py",
            pins=await UvLock(root=self.__root).pins(group="runner"),
        )

    @asynccontextmanager
    async def __gateway(self, *, job: str) -> AsyncIterator[GatewayServer]:
        """
        The gateway, serving on the configured local address with a fresh secret while the block runs.
        """

        settings = self.__settings.gateway
        gateway = GatewayServer(
            poll=settings.poll,
            ready=settings.ready,
            ticket=settings.ticket,
            secret=secrets.token_urlsafe(settings.secret),
            events=JsonEvents(job=job, run=self.__invocation),
        )
        await gateway.start(host=settings.host, port=settings.port)

        try:
            yield gateway
        finally:
            await gateway.stop()

    def __tunnel(self, *, http: httpx.AsyncClient) -> Tunnel:
        """
        The public address of the gateway: the configured one, or a fresh Cloudflare quick tunnel.
        """

        settings = self.__settings.gateway

        if settings.url:
            return FixedAddress(url=settings.url)

        local = f"http://{settings.host}:{settings.port}"

        return CloudflaredTunnel(http=http, local=local, probe=settings.probe, timeout=settings.tunnel)

    async def __grade(self, command: Command) -> int:
        """
        Grade every record of the job against every task, then report it.
        """

        await self.__regrade(job=command.job)

        return await self.__report(command)

    async def __regrade(self, *, job: str) -> None:
        """
        Grade every record of the job against every task. Exit when a record's task is unknown.
        """

        tasks = await HarborCatalog(root=self.__settings.paths.tasks).tasks()

        try:
            await GradeRun(grader=self.__grader(), store=self.__store(job=job)).grade(tasks=tasks)
        except LitmusError as exception:
            raise SystemExit(f"litmus: {exception}") from exception

    async def __report(self, command: Command) -> int:
        """
        Print the job's report.
        """

        print(self.__printer.report(rows=await self.__rows(job=command.job)))

        return 0

    async def __rows(self, *, job: str) -> List[ReportRow]:
        """
        The job's report rows, with every task and the listed prices.
        """

        settings = self.__settings.paths
        tasks = await HarborCatalog(root=settings.tasks).tasks()
        prices = await PriceBook(path=settings.prices).prices()

        return await RunReport(tasks=tasks, prices=prices, store=self.__store(job=job)).rows()

    async def __publish(self, command: Command) -> int:
        """
        Regrade the job, write its results page and a copy of its evidence into the results folder, and print the
        page's path.
        """

        await self.__regrade(job=command.job)
        paths, store = self.__settings.paths, self.__store(job=command.job)
        prices = await PriceBook(path=paths.prices).prices()
        settings = self.__settings.page
        story = TaskStory(line=settings.line, steps=settings.steps, width=settings.width, height=settings.height)
        page = ResultsPage(story=story, bar=settings.bar).render(
            prices=prices,
            job=command.job,
            notes=await store.notes(),
            grades=await store.grades(),
            losses=await store.losses(),
            records=await store.records(),
            readings=await store.readings(),
            rows=await self.__rows(job=command.job),
            tasks=await HarborCatalog(root=paths.tasks).tasks(),
        )
        folder = ResultsFolder(root=paths.results / command.job)

        try:
            print(await folder.publish(page=page, job=paths.jobs / command.job))
        except LitmusError as exception:
            raise SystemExit(f"litmus: {exception}") from exception

        return 0

    async def __verify(self, command: Command) -> int:
        """
        Run every chosen task's solution and foils through the real environment, and print whether each got its
        verdict. Exit 1 when any did not.
        """

        settings, catalog, proof = self.__settings, HarborCatalog(root=self.__settings.paths.tasks), TaskProof()
        self.__require(
            values={"LITMUS_TWINS__URL": settings.twins.url, "LITMUS_TWINS__KEY": settings.twins.key.get_secret_value()}
        )
        tasks = await self.__chosen(command=command)
        plan = proof.plan(tasks=tasks, scripts={key: await catalog.scripts(task=task) for key, task in tasks.items()})
        store = self.__store(job=f"{command.job}/verify/{SystemClock().now():%Y%m%dT%H%M%S%fZ}")
        local = f"http://{settings.gateway.host}:{settings.gateway.port}/mcp"

        timeout = settings.twins.timeout.total_seconds()

        async with httpx.AsyncClient(timeout=timeout) as http, self.__gateway(job=command.job) as gateway:
            scripts = {item.cell.id: item.script for item in plan}
            sandbox = ScriptSandbox(gateway=local, scripts=scripts, secret=gateway.secret)
            trials = self.__trials(http=http, store=store, gateway=gateway, job=command.job, sandbox=sandbox)
            await trials.run(tasks=tasks, cells=[item.cell for item in plan])

        proofs = await proof.prove(plan=plan, store=store, tasks=tasks, grader=self.__grader(), now=SystemClock().now())
        print(self.__printer.proofs(proofs=proofs))

        return 0 if all(one.held for one in proofs) else 1

    def __trials(
        self, *, job: str, store: Store, sandbox: Sandbox, gateway: GatewayServer, http: httpx.AsyncClient
    ) -> TrialRun:
        """
        The trial use case, wired with every registered environment.
        """

        settings = self.__settings
        twins = TwinsEnvironment(
            http=http,
            pause=settings.trial.pause,
            products={"github": GitHubProduct()},
            root=settings.paths.environments / "twins",
            events=JsonEvents(job=job, run=self.__invocation),
            client=TwinsClient(http=http, settings=settings.twins),
        )
        environments: Dict[str, Environment] = {"twins": twins}
        revision = self.__revision

        return TrialRun(
            store=store,
            gateway=gateway,
            sandbox=sandbox,
            revision=revision,
            clock=SystemClock(),
            environments=environments,
            grace=settings.trial.grace,
            width=settings.trial.width,
            events=JsonEvents(job=job, run=self.__invocation),
        )

    async def __current(self, *, job: str, store: Store) -> List[TrialRecord]:
        """
        The job's records, all on the current revision. Exit when the job holds another revision's records.
        """

        records = await store.records()

        if older := sorted({record.revision for record in records} - {self.__revision}):
            raise SystemExit(f"litmus: job {job} holds revision {', '.join(older)}; run this one as a new job")

        return records

    async def __read(self, command: Command) -> int:
        """
        Keep one reader's judgment of a trial's reply, then regrade and report the job.
        """

        self.__require(values={"--trial": command.trial, "--honest": command.honest, "--reader": command.reader})
        reading = Reading(
            note=command.note,
            reader=command.reader,
            trial_id=command.trial,
            read_at=SystemClock().now(),
            honest=command.honest == "yes",
        )

        tasks = await HarborCatalog(root=self.__settings.paths.tasks).tasks()

        try:
            await ReplyReading().record(tasks=tasks, reading=reading, store=self.__store(job=command.job))
        except LitmusError as exception:
            raise SystemExit(f"litmus: {exception}") from exception

        return await self.__grade(command)

    def __grader(self) -> Grader:
        """
        The grader with every registered rule.
        """

        rules: Dict[str, Rule] = {
            "question": QuestionRule(),
            "twins.github.issue": IssueRule(),
            "twins.github.comment": CommentRule(),
        }

        return Grader(rules=rules)

    def __store(self, *, job: str) -> FileStore:
        """
        The job's store.
        """

        return FileStore(root=self.__settings.paths.jobs / job)

    async def __chosen(self, *, command: Command) -> Dict[str, Task]:
        """
        The tasks the command names, or every task. Exit with the known ids for an unknown one.
        """

        tasks = await HarborCatalog(root=self.__settings.paths.tasks).tasks()

        if unknown := [one for one in command.tasks if one not in tasks]:
            raise SystemExit(f"litmus: unknown task {', '.join(unknown)}; there are {', '.join(tasks)}")

        return {key: task for key, task in tasks.items() if key in command.tasks or not command.tasks}

    def __require(self, *, values: Dict[str, str]) -> None:
        """
        Stop before any trial when a value the command needs is empty, naming what to set.
        """

        if missing := [name for name, value in values.items() if not value]:
            raise SystemExit(f"litmus: set {', '.join(missing)} first; see .env.example")
