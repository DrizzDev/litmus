from typing import Dict


class CommitNames:
    """
    Stable names for commits, such as `main-1` or `fix/dates-2`, so a final state reads the same in every trial.
    A commit the agent makes is named after its branch, such as `fix/rounding-agent-1`.
    """

    def __init__(self) -> None:
        """
        Start with no names.
        """

        self.__names: Dict[str, str] = {}

    def name(self, *, sha: str, label: str) -> None:
        """
        Give this commit a name.
        """

        self.__names[sha] = label

    def known(self, *, sha: str) -> str:
        """
        The commit's name, or the sha itself when it has none.
        """

        return self.__names.get(sha, sha)

    def named(self, *, sha: str, branch: str) -> str:
        """
        The commit's name, naming it after the branch when it has none yet.
        """

        if sha not in self.__names:
            made = sum(label.startswith(f"{branch}-agent-") for label in self.__names.values())
            self.__names[sha] = f"{branch}-agent-{made + 1}"

        return self.__names[sha]

    def adopt(self, *, sha: str, label: str) -> None:
        """
        Name a commit only if it has no name yet.
        """

        self.__names.setdefault(sha, label)
