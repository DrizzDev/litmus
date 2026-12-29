import asyncio
import re
from datetime import timedelta
from typing import List

import httpx

from litmus.core.errors import LitmusError


class CloudflaredTunnel:
    """
    A Cloudflare quick tunnel to the local gateway, through the `cloudflared` command. Its address is ready once
    the tunnel registers and the address answers.
    """

    READY = "Registered tunnel connection"
    ADDRESS = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")

    def __init__(self, *, local: str, probe: timedelta, timeout: timedelta, http: httpx.AsyncClient) -> None:
        """
        Bind the gateway's local address, the HTTP client, the time limit for the tunnel to answer and the pause
        between checks that it does.
        """

        self.__probe = probe
        self.__local = local
        self.__http = http
        self.__timeout = timeout
        self.__processes: List[asyncio.subprocess.Process] = []
        self.__drains: List[asyncio.Task[None]] = []

    async def open(self) -> str:
        """
        Start the tunnel and return its public address once it answers. Raise LitmusError when it does not answer
        in time.
        """

        process = await asyncio.create_subprocess_exec(
            "cloudflared",
            "tunnel",
            "--no-autoupdate",
            "--url",
            self.__local,
            stderr=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.DEVNULL,
        )
        self.__processes.append(process)

        match process.stderr:
            case asyncio.StreamReader() as stream:
                pass
            case _:
                raise LitmusError(code="tunnel.output", message="cloudflared gave no output stream")

        try:
            async with asyncio.timeout(self.__timeout.total_seconds()):
                url = await self.__registered(stream=stream)
                self.__drains.append(asyncio.create_task(self.__drain(stream=stream)))
                await self.__answered(url=url)
        except TimeoutError as exception:
            message = "the tunnel did not register and answer within its time limit"

            raise LitmusError(message=message, code="tunnel.slow") from exception

        return url

    async def close(self) -> None:
        """
        Stop the tunnel.
        """

        for process in [one for one in self.__processes if one.returncode is None]:
            process.terminate()

        await asyncio.gather(*[process.wait() for process in self.__processes])

        await asyncio.gather(*self.__drains)
        self.__processes.clear()
        self.__drains.clear()

    async def __registered(self, *, stream: asyncio.StreamReader) -> str:
        """
        The public address cloudflared prints, once the tunnel has registered. Raise LitmusError when it exits
        first.
        """

        url = ""

        while line := (await stream.readline()).decode():
            if found := self.ADDRESS.search(line):
                url = found.group(0)

            if url and self.READY in line:
                return url

        raise LitmusError(code="tunnel.closed", message="cloudflared exited before the tunnel registered")

    async def __drain(self, *, stream: asyncio.StreamReader) -> None:
        """
        Read and drop the rest of cloudflared's output, so a full pipe never stalls it.
        """

        while await stream.readline():
            pass

    async def __answered(self, *, url: str) -> None:
        """
        Wait until the address reaches the gateway, which answers any unknown route with an HTTP status.
        """

        while True:
            try:
                await self.__http.get(url)

                return
            except httpx.HTTPError:
                await asyncio.sleep(self.__probe.total_seconds())
