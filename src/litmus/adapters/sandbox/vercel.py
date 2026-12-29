import asyncio
import base64
import json
from pathlib import Path
from typing import Any, Dict, List, override
from urllib.parse import urlsplit

import httpx
from pydantic import SecretStr, ValidationError

from litmus.adapters.sandbox.schemas import ModelSettings, VercelSettings
from litmus.core.constants import FailureKind
from litmus.core.interfaces import Sandbox
from litmus.core.schemas import AgentRun, Cell, Task, TrialFailure


class VercelSandbox(Sandbox):
    """
    Run one agent per fresh Vercel Sandbox through Vercel's REST API. The sandbox's network rules add the model key
    and the gateway secret on the way out, and allow only the model, the gateway and the package index.
    """

    TAIL = 1500

    def __init__(
        self,
        *,
        turns: int,
        agent: Path,
        gateway: str,
        secret: SecretStr,
        model: ModelSettings,
        vercel: VercelSettings,
        http: httpx.AsyncClient,
    ) -> None:
        """
        Bind the HTTP client, the model and sandbox settings, the harness, the turn limit and the gateway.
        """

        claims = self.__claims(token=vercel.token.get_secret_value())
        self.__http = http
        self.__team = claims["owner_id"]
        self.__model = model
        self.__agent = agent
        self.__turns = turns
        self.__vercel = vercel
        self.__secret = secret
        self.__gateway = gateway
        self.__project = claims["project_id"]

    @override
    async def run(self, *, role: str, cell: Cell, task: Task, ticket: str) -> AgentRun:
        """
        The agent's run, or a failure when the sandbox could not run it. The sandbox is stopped either way.
        """

        job = {
            "role": role,
            "model": cell.model,
            "tries": self.__model.tries,
            "turns": self.__turns,
            "effort": cell.effort,
            "prompt": task.prompt,
            "ticket": ticket,
            "gateway": self.__gateway,
            "timeout": self.__model.timeout.total_seconds(),
            "deadline": task.limit.total_seconds(),
            "endpoint": self.__model.url,
        }

        try:
            output = await self.__sandboxed(job=job)
        except httpx.HTTPStatusError as exception:
            return self.__failed(
                kind=self.__kind(status=exception.response.status_code), message=f"vercel: {exception}"
            )
        except httpx.HTTPError as exception:
            return self.__failed(kind=FailureKind.RETRYABLE, message=f"vercel: {exception}")

        if output["code"]:
            return self.__failed(kind=FailureKind.RETRYABLE, message=output["stderr"][-self.TAIL :])

        try:
            return AgentRun.model_validate_json(output["stdout"])
        except ValidationError as exception:
            message = f"the harness printed no run: {exception.errors()[0]['msg']}; {output['stderr'][-self.TAIL :]}"

            return self.__failed(message=message, kind=FailureKind.RETRYABLE)

    def __failed(self, *, message: str, kind: FailureKind) -> AgentRun:
        """
        A run the sandbox could not finish.
        """

        return AgentRun(failures=[TrialFailure(kind=kind, message=message)])

    def __kind(self, *, status: int) -> FailureKind:
        """
        The failure kind of a refused Vercel request: a rate limit or a server error passes, any other refusal stays.
        """

        match status:
            case 429:
                return FailureKind.RETRYABLE
            case _ if status < 500:
                return FailureKind.PERMANENT
            case _:
                return FailureKind.RETRYABLE

    async def __sandboxed(self, *, job: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a sandbox, install the harness, close the package index, run the job and stop the sandbox, also when
        a step fails.
        """

        session, agent = await self.__create(), await asyncio.to_thread(self.__agent.read_text)
        install = ["-m", "pip", "install", "--quiet", "--disable-pip-version-check", *self.__vercel.packages.split()]

        try:
            if (done := await self.__command(args=install, session=session))["code"]:
                return done

            policy = self.__policy(indexes=False)
            await self.__request(body=policy, method="POST", path=f"/v2/sandboxes/sessions/{session}/network-policy")

            return await self.__command(session=session, args=["-c", agent, json.dumps(job)])
        finally:
            await self.__request(body={}, method="POST", path=f"/v2/sandboxes/sessions/{session}/stop")

    async def __create(self) -> str:
        """
        Create the sandbox with its network rules, and return its session id.
        """

        vercel = self.__vercel
        body = {
            "region": vercel.region,
            "timeout": int(vercel.timeout.total_seconds() * 1000),
            "projectId": self.__project,
            "resources": {"vcpus": vercel.cpus},
            "persistent": False,
            "networkPolicy": self.__policy(indexes=True),
        }

        return (await self.__request(body=body, method="POST", path="/v3/sandboxes"))["session"]["id"]

    def __policy(self, *, indexes: bool) -> Dict[str, Any]:
        """
        The sandbox's network rules: the model API and the gateway, each with its secret header added on the way out,
        and the package index while the harness installs.
        """

        model = [{"transform": [{"headers": {"authorization": f"Bearer {self.__model.key.get_secret_value()}"}}]}]
        gateway = [{"transform": [{"headers": {"x-litmus-gateway": self.__secret.get_secret_value()}}]}]
        hosts: Dict[str, Any] = {host: [] for host in self.__vercel.indexes.split(",") if indexes}
        hosts.update({urlsplit(self.__model.url).netloc: model, urlsplit(self.__gateway).netloc: gateway})

        return {"allow": hosts}

    async def __command(self, *, session: str, args: List[str]) -> Dict[str, Any]:
        """
        Run python3 with these arguments and collect its output from the command's stream. When the stream ends
        before the command does, read the rest from the command's logs and its exit code.
        """

        address = f"{self.__vercel.api}/v2/sandboxes/sessions/{session}/cmd"
        body = {"args": args, "logs": True, "wait": True, "command": "python3"}
        output: Dict[str, Any] = {"id": "", "code": -1, "stdout": "", "stderr": ""}

        try:
            async with self.__http.stream(
                "POST", address, json=body, params=self.__query(), headers=self.__auth()
            ) as sent:
                sent.raise_for_status()

                async for line in sent.aiter_lines():
                    self.__take(output=output, item=json.loads(line))
        except httpx.TransportError:
            if not output["id"]:
                raise

        if output["code"] < 0 and output["id"]:
            await self.__recover(output=output, session=session)

        return output

    async def __recover(self, *, session: str, output: Dict[str, Any]) -> None:
        """
        Read a command's whole output from its logs, then wait for its exit code.
        """

        path = f"/v2/sandboxes/sessions/{session}/cmd/{output['id']}"
        address = f"{self.__vercel.api}{path}/logs"
        output.update(stderr="", stdout="")

        async with self.__http.stream("GET", address, params=self.__query(), headers=self.__auth()) as sent:
            sent.raise_for_status()

            async for line in sent.aiter_lines():
                self.__take(output=output, item=json.loads(line))

        done = await self.__http.get(
            f"{self.__vercel.api}{path}", params={**self.__query(), "wait": "true"}, headers=self.__auth()
        )
        self.__take(output=output, item=done.raise_for_status().json())

    def __take(self, *, item: Dict[str, Any], output: Dict[str, Any]) -> None:
        """
        Add one stream line to the output: a log chunk, or the finished command's exit code.
        """

        match item:
            case {"stream": "stdout" | "stderr" as stream, "data": str() as data}:
                output[stream] += data
            case {"stream": "error", "data": {"message": message}}:
                output["stderr"] += message
            case {"command": {"exitCode": int() as code}}:
                output["code"] = code
            case {"command": {"id": str() as command}}:
                output["id"] = command
            case _:
                return

    async def __request(self, *, path: str, method: str, body: Dict[str, Any]) -> Any:
        """
        One Vercel API call as the project.
        """

        address = f"{self.__vercel.api}{path}"
        answer = await self.__http.request(method, address, json=body, params=self.__query(), headers=self.__auth())
        answer.raise_for_status()

        return answer.json()

    def __query(self) -> Dict[str, str]:
        """
        The team every call names.
        """

        return {"teamId": self.__team}

    def __auth(self) -> Dict[str, str]:
        """
        The project's token.
        """

        return {"authorization": f"Bearer {self.__vercel.token.get_secret_value()}"}

    def __claims(self, *, token: str) -> Dict[str, Any]:
        """
        The token's team and project, read from its payload without verifying it, as Vercel's own SDK does.
        """

        payload = token.split(".")[1]

        return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
