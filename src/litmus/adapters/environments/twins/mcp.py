from typing import Any, Dict, List

import httpx

from litmus.adapters.environments.twins.marks import TwinMarks
from litmus.core.constants import FailureKind
from litmus.core.errors import TrialError
from litmus.core.schemas import ToolAnswer


class McpTools:
    """
    One world's MCP tools, called as the agent over JSON-RPC.
    """

    def __init__(self, *, token: str, address: str, http: httpx.AsyncClient) -> None:
        """
        Bind the HTTP client, the twin's MCP address and the agent's token, which names the world.
        """

        self.__http = http
        self.__address = address
        self.__headers = {"authorization": f"Bearer {token}", "accept": "application/json, text/event-stream"}

    async def list(self) -> List[Dict[str, Any]]:
        """
        Every tool the twin offers, with its description and input schema.
        """

        return (await self.__rpc(params={}, method="tools/list"))["tools"]

    async def call(self, *, name: str, args: Dict[str, Any]) -> ToolAnswer:
        """
        Call one tool and return the twin's answer without its bookkeeping, also when the twin marked it an error.
        """

        result = await self.__rpc(method="tools/call", params={"name": name, "arguments": args})
        text = "".join(part["text"] for part in result["content"] if part["type"] == "text")

        return ToolAnswer(text=TwinMarks().clean(text=text), error=result.get("isError", False))

    async def __rpc(self, *, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        One JSON-RPC request. Raise TrialError for an HTTP or protocol error, naming the status but never the address.
        """

        body = {"id": 1, "method": method, "params": params, "jsonrpc": "2.0"}
        answer = await self.__http.post(self.__address, json=body, headers=self.__headers)

        if answer.is_error:
            message = f"{method}: {answer.status_code} {answer.reason_phrase}"

            raise TrialError(message=message, code="twins.mcp", kind=FailureKind.RETRYABLE)

        if error := answer.json().get("error"):
            raise TrialError(
                kind=FailureKind.RETRYABLE, code="twins.mcp", message=f"{method}: {error.get('message', '')}"
            )

        return answer.json()["result"]
