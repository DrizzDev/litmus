from typing import Any, Dict, List

import httpx

from litmus.adapters.environments.twins.schemas import TwinsSettings
from litmus.adapters.environments.twins.world import WorldApi
from litmus.core.constants import FailureKind
from litmus.core.errors import TrialError


class TwinsClient:
    """
    The twins server's operator API: open a founded world with one token per person, and remove it after the trial.
    """

    def __init__(self, *, http: httpx.AsyncClient, settings: TwinsSettings) -> None:
        """
        Bind the shared HTTP client, the server address, its key and the world lease.
        """

        self.__http = http
        self.__settings = settings

    async def open(self, *, name: str, product: str, people: List[str], rows: Dict[str, List[Any]]) -> WorldApi:
        """
        Create a world of this product, founded with these rows, and return its API with each person's token.
        """

        lease = int(self.__settings.lease.total_seconds())
        scenario = {"name": name, "state": rows}
        body = {"lease": lease, "people": people, "product": product, "scenario": scenario}
        made = await self.__call(body=body, method="POST", path="/worlds")
        tokens = {item["person"]: item["token"] for item in made["connections"]}
        first = made["connections"][0]

        return WorldApi(tokens=tokens, api=first["api"], http=self.__http, mcp=first["mcp"], id=made["world"]["id"])

    async def close(self, *, world: WorldApi) -> None:
        """
        Remove the world.
        """

        await self.__call(body=None, method="DELETE", path=f"/worlds/{world.id}")

    async def __call(self, *, body: Any, path: str, method: str) -> Any:
        """
        Call the operator API with the server key. Raise TrialError for an error answer, naming its status but not
        its body, which a published reason must not carry.
        """

        secret = self.__settings.key.get_secret_value()
        address = self.__settings.url.rstrip("/") + path
        headers = {"authorization": f"Bearer {secret}"}
        answer = await self.__http.request(method, address, json=body, headers=headers)

        if answer.is_error:
            message = f"{method} {path} answered {answer.status_code} {answer.reason_phrase}"

            raise TrialError(message=message, code="twins.refused", kind=FailureKind.RETRYABLE)

        match answer.content:
            case b"":
                return {}
            case _:
                return answer.json()
