from typing import Any, Dict, List, Protocol

from litmus.adapters.environments.twins.interfaces.trial import ProductTrial
from litmus.adapters.environments.twins.world import WorldApi


class Product(Protocol):
    """
    A twin product, such as GitHub: a seed's founding rows and people, the agent's role, and its trials.
    """

    def rows(self, *, seed: Dict[str, Any]) -> Dict[str, List[Any]]:
        """
        The rows the twin's world is founded with.
        """
        ...

    def people(self, *, seed: Dict[str, Any]) -> List[str]:
        """
        Everyone who needs a token: the agent first, then the people the seed acts as.
        """
        ...

    def role(self, *, seed: Dict[str, Any]) -> str:
        """
        The agent's standing instruction.
        """
        ...

    def start(self, *, api: WorldApi, seed: Dict[str, Any]) -> ProductTrial:
        """
        One trial of this product on an opened world.
        """
        ...
