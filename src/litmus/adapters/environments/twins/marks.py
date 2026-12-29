import json
from typing import ClassVar

from pydantic import JsonValue


class TwinMarks:
    """
    Takes the twin's own bookkeeping off a tool answer, so the agent sees only what the real product would send.
    """

    PLACE: ClassVar[str] = "$described"

    def clean(self, *, text: str) -> str:
        """
        The answer without the twin's bookkeeping, at any depth. A text that is not JSON is kept as it is.
        """

        try:
            value = json.loads(text)
        except json.JSONDecodeError:
            return text

        return json.dumps(self.__strip(value=value))

    def __strip(self, *, value: JsonValue) -> JsonValue:
        """
        The value with the bookkeeping key removed from every object in it.
        """

        match value:
            case dict():
                return {key: self.__strip(value=one) for key, one in value.items() if key != self.PLACE}
            case list():
                return [self.__strip(value=one) for one in value]
            case _:
                return value
