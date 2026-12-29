import asyncio
import hashlib
import json
from datetime import datetime, timedelta
from typing import Dict, List

from pydantic import JsonValue

from litmus.core.constants import FailureKind
from litmus.core.errors import ErrorText, TrialError
from litmus.core.interfaces import Clock, Environment, EventLog, Gateway, Sandbox, Session, Store
from litmus.core.schemas import AgentRun, Cell, LostTrial, Task, TrialRecord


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
                return await self.__lose(cell=cell, code=exception.code, kind=exception.kind, reason=exception.message)
            except Exception as exception:  # one trial's defect must not stop the others or leak their sandboxes
                reason = ErrorText().describe(exception=exception)

                return await self.__lose(cell=cell, reason=reason, code="trial.crashed", kind=FailureKind.PERMANENT)

            await self.__store.save(record=record)
            outcome = {"trial.calls": len(record.calls), "trial.reached": record.outcome.reached}
            self.__events.event(name="trial.finished", facts={**self.__facts(cell=cell), **outcome})

    async def __lose(self, *, code: str, cell: Cell, reason: str, kind: FailureKind) -> None:
        """
        Keep and log a trial the infrastructure failed.
        """

        loss = LostTrial(cell=cell, code=code, kind=kind, reason=reason, trial_id=cell.id, lost_at=self.__clock.now())
        await self.__store.lose(loss=loss)
        failure = {"failure.code": code, "failure.kind": kind.value, "failure.reason": reason}
        self.__events.event(name="trial.failed", facts={**self.__facts(cell=cell), **failure})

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
            limits=run.limits,
            prompt=task.prompt,
            started_at=started,
            role=session.role(),
            duration=run.duration,
            failures=run.failures,
            finished=run.finished,
            revision=self.__revision,
            surface=self.__surface(session=session),
            tools=[tool.name for tool in session.tools()],
        )

    async def __limited(self, *, cell: Cell, task: Task, ticket: str, session: Session) -> AgentRun:
        """
        The agent's run. The harness stops itself at the task's limit and reports its tokens; a run still going after
        the grace period has no tokens to report, so raise TrialError for it.
        """

        try:
            async with asyncio.timeout((task.limit + self.__grace).total_seconds()):
                return await self.__sandbox.run(cell=cell, task=task, ticket=ticket, role=session.role())
        except TimeoutError as exception:
            message = "the harness ran past its time limit and the grace period"

            raise TrialError(message=message, code="sandbox.overran", kind=FailureKind.RETRYABLE) from exception

    def __surface(self, *, session: Session) -> str:
        """
        The SHA-256 of the tools the session offers, as JSON, so two trials with the same digest saw the same tools.
        """

        specs = [tool.model_dump(mode="json") for tool in session.tools()]

        return hashlib.sha256(json.dumps(specs, sort_keys=True).encode()).hexdigest()

    def __ran(self, *, run: AgentRun) -> None:
        """
        Raise TrialError when the sandbox, not the agent, failed the run.
        """

        if failure := next((one for one in run.failures if one.kind is not FailureKind.BUDGET_EXCEEDED), None):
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
