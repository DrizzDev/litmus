from typing import Any, Dict, Mapping

import httpx

from litmus.adapters.environments.twins.refusal import Refusal


class WorldApi:
    """
    One opened world's product API on the twins server, called as any of the world's people.
    """

    def __init__(self, *, id: str, api: str, mcp: str, tokens: Dict[str, str], http: httpx.AsyncClient) -> None:
        """
        Bind the world id, its API and MCP addresses, the shared HTTP client and one token per person.
        """

        self.id = id
        self.mcp = mcp
        self.__api = api.rstrip("/")
        self.__http = http
        self.__tokens = tokens

    async def send(self, *, by: str, body: Any, path: str, accept: str, method: str, params: Mapping[str, Any]) -> str:
        """
        Send one request as this person and return the answer's text. Raise Refusal for an error status.
        """

        headers = {"accept": accept, "authorization": f"Bearer {self.__tokens[by]}"}
        answer = await self.__http.request(method, self.__api + path, json=body, params=dict(params), headers=headers)

        if answer.is_error:
            raise self.__refusal(path=path, answer=answer, method=method)

        return answer.text

    def __refusal(self, *, path: str, method: str, answer: httpx.Response) -> Refusal:
        """
        The typed refusal for an error answer, read from GitHub's error shape when the body has one.
        """

        try:
            sent = answer.json()
        except ValueError:
            sent = {"message": answer.text}

        errors = [self.__error(item=item) for item in sent.get("errors", [])]
        status = answer.status_code

        message = "; ".join([sent.get("message", ""), *errors])

        return Refusal(path=path, method=method, status=status, message=message)

    def __error(self, *, item: Any) -> str:
        """
        One listed error as text.
        """

        match item:
            case {"message": message}:
                return str(message)
            case {"code": code}:
                return str(code)
            case _:
                return str(item)

    def token(self, *, person: str) -> str:
        """
        One person's token for this world.
        """

        return self.__tokens[person]
