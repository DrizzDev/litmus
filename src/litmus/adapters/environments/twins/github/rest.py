import json
from types import MappingProxyType
from typing import Any, Dict, Mapping

from litmus.adapters.environments.twins.refusal import Refusal
from litmus.adapters.environments.twins.world import WorldApi


class GitHubApi:
    """
    GitHub's REST and GraphQL API on one world. `repo` calls a route under the seed's repository, `rest` an
    absolute route; both parse JSON, and `text` returns a non-JSON media type as it is.
    """

    JSON = "application/vnd.github+json"

    def __init__(self, *, home: str, api: WorldApi) -> None:
        """
        Bind the world API and the repository path, such as /repos/ledgerly/invoices.
        """

        self.home = home
        self.__api = api

    async def __rest(
        self,
        *,
        by: str,
        path: str,
        body: Any = None,
        method: str = "GET",
        params: Mapping[str, Any] = MappingProxyType({}),
    ) -> Any:
        """
        Call one absolute route as this person and return its JSON, or an empty object for an empty answer.
        """

        text = await self.__api.send(by=by, body=body, path=path, method=method, params=params, accept=self.JSON)

        match text:
            case "":
                return {}
            case _:
                return json.loads(text)

    async def repo(
        self,
        *,
        by: str,
        path: str,
        body: Any = None,
        method: str = "GET",
        params: Mapping[str, Any] = MappingProxyType({}),
    ) -> Any:
        """
        Call one route under the repository as this person and return its JSON.
        """

        return await self.__rest(by=by, body=body, method=method, params=params, path=self.home + path)

    async def graph(self, *, by: str, query: str, variables: Dict[str, Any]) -> Any:
        """
        Run one GraphQL query as this person and return its data. Raise Refusal when it answers with errors.
        """

        body = {"query": query, "variables": variables}
        answer = await self.__rest(by=by, body=body, method="POST", path="/graphql")

        if errors := [error.get("message", "") for error in answer.get("errors", [])]:
            raise Refusal(status=200, method="POST", path="/graphql", message="; ".join(errors))

        return answer["data"]
