from typing import Any, Dict

from litmus.adapters.environments.twins.github.builder import SeedBuilder
from litmus.adapters.environments.twins.github.names import CommitNames
from litmus.adapters.environments.twins.github.reader import StateReader
from litmus.adapters.environments.twins.github.rest import GitHubApi


class GitHubTrial:
    """
    One trial's GitHub world: built from the seed, then read back. Commit names are shared by both, so the same
    state reads the same in every trial.
    """

    def __init__(self, *, api: GitHubApi, seed: Dict[str, Any]) -> None:
        """
        Bind the world's API and the seed.
        """

        names = CommitNames()
        self.__builder = SeedBuilder(api=api, seed=seed, names=names)
        self.__reader = StateReader(api=api, seed=seed, names=names)

    async def build(self) -> None:
        """
        Build the seed's code, labels, branches and pull requests.
        """

        await self.__builder.build()

    async def read(self) -> Dict[str, Any]:
        """
        The repository's state.
        """

        return await self.__reader.read()
