import asyncio
from datetime import datetime, timedelta
from typing import Dict, List

from pydantic import JsonValue

from litmus.core.constants import FailureKind
from litmus.core.errors import TrialError
from litmus.core.interfaces import Clock, Environment, EventLog, Gateway, Sandbox, Session, Store
from litmus.core.schemas import AgentRun, Cell, Task, TrialFailure, TrialRecord


class TrialRun:
    """
    Run trials: open a fresh environment, admit it to the gateway, run the agent in its sandbox, read the final
    state and keep the record. A trial the infrastructure failed keeps no record, so a rerun tries it again; a
    trial the agent ran out of budget on is kept and graded.
    """

    def __init__(
        self,
        *,
        width: int,
        clock: Clock,
        store: Store,
        revision: str,
        events: EventLog,
        gateway: Gateway,
        grace: timedelta,
        sandbox: Sandbox,
        environments: Dict[str, Environment],
    ) -> None:
        """
        Bind the ports, the revision, the registered environments, the trials in flight at once and the trial limit.
        """

        self.__store = store
        self.__clock = clock
        self.__events = events
        self.__gateway = gateway
        self.__sandbox = sandbox
        self.__revision = revision
        self.__environments = environments
        self.__width = asyncio.Semaphore(width)
        self.__grace = grace

    async def run(self, *, cells: List[Cell], tasks: Dict[str, Task]) -> None:
        """
        Run every cell, at most `width` at once.
        """

        await asyncio.gather(*[self.__bounded(cell=cell, task=tasks[cell.task_id]) for cell in cells])

    async def __bounded(self, *, cell: Cell, task: Task) -> None:
        """
        Run one cell when a slot is free, and keep its record unless the infrastructure failed it.
        """

        async with self.__width:
            started = self.__clock.now()
            self.__events.event(name="trial.started", facts=self.__facts(cell=cell))

            try:
                record = await self.__trial(cell=cell, task=task, started=started)
            except TrialError as exception:
                failure = {"failure.code": exception.code, "failure.kind": exception.kind.value}
                facts = {**self.__facts(cell=cell), **failure, "failure.reason": exception.message}
                self.__events.event(facts=facts, name="trial.failed")

                return

            await self.__store.save(record=record)
            outcome = {"trial.calls": len(record.calls), "trial.reached": record.outcome.reached}
            self.__events.event(name="trial.finished", facts={**self.__facts(cell=cell), **outcome})

    def __facts(self, *, cell: Cell) -> Dict[str, JsonValue]:
        """
        The facts every trial event carries.
        """

        return {"model": cell.model, "trial.id": cell.id, "task.id": cell.task_id, "variant": cell.variant.value}

    async def __trial(self, *, cell: Cell, task: Task, started: datetime) -> TrialRecord:
        """
        One trial, start to finish. The environment is abandoned when the run fails or is cancelled.
        """

        session = await self.__environment(provider=task.provider).open(task=task, variant=cell.variant)
        ticket = self.__gateway.admit(session=session, trial_id=cell.id)

        try:
            run = await self.__limited(cell=cell, task=task, ticket=ticket, session=session)
            self.__ran(run=run)
        except BaseException:
            self.__gateway.release(ticket=ticket)
            await session.abandon()

            raise

        calls = self.__gateway.release(ticket=ticket)
        outcome = await session.finish()

        return TrialRecord(
            cell=cell,
            id=cell.id,
            calls=calls,
            outcome=outcome,
            reply=run.reply,
            usage=run.usage,
            started_at=started,
            role=session.role(),
            duration=run.duration,
            failures=run.failures,
            finished=run.finished,
            revision=self.__revision,
            tools=[tool.name for tool in session.tools()],
        )

    async def __limited(self, *, cell: Cell, task: Task, ticket: str, session: Session) -> AgentRun:
        """
        The agent's run, or a budget failure when it passes the trial limit.
        """

        try:
            async with asyncio.timeout((task.limit + self.__grace).total_seconds()):
                return await self.__sandbox.run(cell=cell, task=task, ticket=ticket, role=session.role())
        except TimeoutError:
            return AgentRun(failures=[TrialFailure(kind=FailureKind.BUDGET, message="the trial ran out of time")])

    def __ran(self, *, run: AgentRun) -> None:
        """
        Raise TrialError when the sandbox, not the agent, failed the run.
        """

        if failure := next((one for one in run.failures if one.kind is not FailureKind.BUDGET), None):
            raise TrialError(kind=failure.kind, code="sandbox.failed", message=failure.message)

    def __environment(self, *, provider: str) -> Environment:
        """
        The registered environment provider by name. Raise TrialError naming the registered ones.
        """

        if provider not in self.__environments:
            known = ", ".join(sorted(self.__environments))

            raise TrialError(
                kind=FailureKind.PERMANENT,
                code="environments.unknown",
                message=f"no provider {provider}; there are {known}",
            )

        return self.__environments[provider]
