import asyncio
import hmac
import secrets
from datetime import timedelta
from typing import Any, Dict, List

import uvicorn
from mcp import types
from mcp.server.context import ServerRequestContext
from mcp.server.lowlevel import Server
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request

from litmus.adapters.gateway.schemas import Admission
from litmus.core.errors import LitmusError
from litmus.core.interfaces import EventLog, Session
from litmus.core.schemas import Call, ToolAnswer


class GatewayServer:
    """
    An MCP server between sandboxes and open sessions. A request carries the gateway secret and its trial's ticket,
    and sees only that trial's tools and a `wait` tool. The gateway records every call it answers.
    """

    TICKET = "x-litmus-ticket"
    SECRET = "x-litmus-gateway"
    WAIT = types.Tool(
        name="wait",
        description="Pause before you look at something again.",
        input_schema={"type": "object", "required": ["seconds"], "properties": {"seconds": {"type": "number"}}},
    )

    def __init__(self, *, secret: str, ticket: int, poll: timedelta, events: EventLog, ready: timedelta) -> None:
        """
        Bind the gateway secret, the ticket size in bytes, the event log, how often a wait looks again and how
        long the server may take to listen.
        """

        self.__poll = poll
        self.__ready = ready
        self.__secret = secret
        self.__ticket = ticket
        self.__events = events
        self.__admitted: Dict[str, Admission] = {}
        self.__servers: List[uvicorn.Server] = []
        self.__tasks: List[asyncio.Task[None]] = []

    @property
    def secret(self) -> str:
        """
        The secret every sandbox request must carry, for the sandbox's network rules to add.
        """

        return self.__secret

    def admit(self, *, trial_id: str, session: Session) -> str:
        """
        Admit a trial's session and return its ticket.
        """

        ticket = secrets.token_urlsafe(self.__ticket)
        self.__admitted[ticket] = Admission(session=session, trial_id=trial_id)

        return ticket

    def release(self, *, ticket: str) -> List[Call]:
        """
        Forget a session and return every call it passed; later calls with its ticket are refused.
        """

        return self.__admitted.pop(ticket).calls

    async def start(self, *, host: str, port: int) -> None:
        """
        Serve MCP at `/mcp` until stopped, and return once the server listens. Raise LitmusError when it stops or
        does not listen in time.
        """

        mcp = Server("litmus-gateway", on_list_tools=ToolsHandler(gateway=self), on_call_tool=CallHandler(gateway=self))
        guard = TransportSecuritySettings(enable_dns_rebinding_protection=False)
        app = mcp.streamable_http_app(host=host, json_response=True, stateless_http=True, transport_security=guard)
        server = uvicorn.Server(uvicorn.Config(app, host=host, port=port, log_level="warning", lifespan="on"))
        self.__servers.append(server)
        serving = asyncio.create_task(server.serve())
        self.__tasks.append(serving)

        try:
            async with asyncio.timeout(self.__ready.total_seconds()):
                await self.__listening(server=server, serving=serving)
        except TimeoutError as exception:
            message = f"the gateway did not listen on {host}:{port} in time"

            raise LitmusError(message=message, code="gateway.start") from exception

    async def __listening(self, *, server: uvicorn.Server, serving: asyncio.Task[None]) -> None:
        """
        Wait until the server listens. Raise LitmusError when it stopped first, such as when the port is taken.
        """

        while not server.started:
            if serving.done():
                raise LitmusError(code="gateway.start", message="the gateway stopped before it listened")

            await asyncio.sleep(self.__poll.total_seconds())

    async def stop(self) -> None:
        """
        Stop serving.
        """

        for server in self.__servers:
            server.should_exit = True

        await asyncio.gather(*self.__tasks)
        self.__servers.clear()
        self.__tasks.clear()

    async def offer(self, *, ctx: ServerRequestContext[Any, Any]) -> types.ListToolsResult:
        """
        The trial's tools and the wait tool.
        """

        session = self.__admission(ctx=ctx).session
        tools = [
            types.Tool(name=one.name, description=one.description, input_schema=one.parameters)
            for one in session.tools()
        ]

        return types.ListToolsResult(tools=[*tools, self.WAIT])

    async def answer(
        self, *, ctx: ServerRequestContext[Any, Any], params: types.CallToolRequestParams
    ) -> types.CallToolResult:
        """
        Run one call in the trial's session, or let time pass for the wait tool, and record it.
        """

        admission = self.__admission(ctx=ctx)

        match params.arguments:
            case dict() as sent:
                args: Dict[str, Any] = dict(sent)
            case _:
                args = {}

        answer = await self.__answer(args=args, tool=params.name, session=admission.session)
        admission.calls.append(Call(args=args, tool=params.name, error=answer.error, result=answer.text))
        facts = {"tool": params.name, "trial.id": admission.trial_id, "tool.error": answer.error}
        self.__events.event(facts=facts, name="gateway.call")

        return types.CallToolResult(is_error=answer.error, content=[types.TextContent(type="text", text=answer.text)])

    async def __answer(self, *, tool: str, session: Session, args: Dict[str, Any]) -> ToolAnswer:
        """
        The session's answer to one call, or the end of a wait.
        """

        if tool != self.WAIT.name:
            return await session.call(args=args, tool=tool)

        match args.get("seconds"):
            case int() | float() as seconds:
                await session.wait(seconds=float(seconds))

                return ToolAnswer(text="done")
            case _:
                return ToolAnswer(error=True, text="seconds must be a number")

    def __admission(self, *, ctx: ServerRequestContext[Any, Any]) -> Admission:
        """
        The trial the request's ticket names. Raise LitmusError for a wrong secret or an unknown ticket.
        """

        match ctx.request:
            case Request(headers=headers):
                pass
            case _:
                raise LitmusError(code="gateway.transport", message="only HTTP requests are served")

        if not hmac.compare_digest(headers.get(self.SECRET, ""), self.__secret):
            raise LitmusError(code="gateway.denied", message="the gateway secret is missing or wrong")

        if (admission := self.__admitted.get(headers.get(self.TICKET, ""))) is None:
            raise LitmusError(code="gateway.ticket", message="no open session has this ticket")

        return admission


class ToolsHandler:
    """
    The MCP SDK's `tools/list` handler, which it calls by position, passed on to the gateway.
    """

    def __init__(self, *, gateway: GatewayServer) -> None:
        """
        Bind the gateway.
        """

        self.__gateway = gateway

    # called by position: the MCP SDK passes the request context and the parameters
    async def __call__(self, ctx: ServerRequestContext[Any, Any], _params: Any) -> types.ListToolsResult:
        """
        The tools of the trial the request names.
        """

        return await self.__gateway.offer(ctx=ctx)


class CallHandler:
    """
    The MCP SDK's `tools/call` handler, which it calls by position, passed on to the gateway.
    """

    def __init__(self, *, gateway: GatewayServer) -> None:
        """
        Bind the gateway.
        """

        self.__gateway = gateway

    # called by position: the MCP SDK passes the request context and the parameters
    async def __call__(
        self, ctx: ServerRequestContext[Any, Any], params: types.CallToolRequestParams
    ) -> types.CallToolResult:
        """
        The answer to one call of the trial the request names.
        """

        return await self.__gateway.answer(ctx=ctx, params=params)
