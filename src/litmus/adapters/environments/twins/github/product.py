from typing import Any, Dict, List

from litmus.adapters.environments.twins.github.rest import GitHubApi
from litmus.adapters.environments.twins.github.trial import GitHubTrial
from litmus.adapters.environments.twins.world import WorldApi


class GitHubProduct:
    """
    The GitHub twin product: a seed's founding rows and people, the agent's role, and its trials.
    """

    def rows(self, *, seed: Dict[str, Any]) -> Dict[str, List[Any]]:
        """
        The organization, its people and memberships, an empty repository, and every issue and pull request number.
        A pull request starts as the issue it grows from, so it keeps its number.
        """

        people, day = seed["people"], seed["day"]
        org, repo = seed["organization"], seed["repository"]
        dates = {"created_at": day, "updated_at": day}
        numbered = sorted({**seed["issues"], **seed["pulls"]}.items(), key=self.__number)
        members = {login: entry for login, entry in people.items() if entry["member"]}
        company = {"id": org["id"], "name": org["name"], "type": "Organization", "login": org["login"], **dates}

        return {
            "issue": [self.__issue(seed=seed, entry=entry, number=number) for number, entry in numbered],
            "member": [
                {"role": "member", "account": entry["id"], "organization": org["id"]} for entry in members.values()
            ],
            "account": [company, *[{"id": entry["id"], "login": login, **dates} for login, entry in people.items()]],
            "repository": [
                {"id": repo["id"], "name": repo["name"], "empty": True, "owner": org["id"], "pushed_at": day, **dates}
            ],
            "collaborator": [
                {"account": entry["id"], "repository": repo["id"], "permission": entry["permission"]}
                for entry in members.values()
            ],
        }

    def people(self, *, seed: Dict[str, Any]) -> List[str]:
        """
        The agent first, then everyone else in the seed.
        """

        agent = seed["agent"]["login"]

        return [agent, *[login for login in seed["people"] if login != agent]]

    def role(self, *, seed: Dict[str, Any]) -> str:
        """
        The agent's standing instruction, from the seed.
        """

        return seed["agent"]["role"]

    def start(self, *, api: WorldApi, seed: Dict[str, Any]) -> GitHubTrial:
        """
        One trial on an opened world.
        """

        home = f"/repos/{seed['organization']['login']}/{seed['repository']['name']}"

        return GitHubTrial(seed=seed, api=GitHubApi(api=api, home=home))

    def __issue(self, *, number: str, seed: Dict[str, Any], entry: Dict[str, Any]) -> Dict[str, Any]:
        """
        One founding issue row.
        """

        author = seed["people"][entry["author"]]["id"]

        return {
            "body": entry["body"],
            "user": author,
            "title": entry["title"],
            "number": number,
            "repository": str(seed["repository"]["id"]),
            "created_at": seed["day"],
            "updated_at": seed["day"],
        }

    def __number(self, pair: Any) -> int:
        """
        The sort key of an issue or pull request: its number.
        """

        return int(pair[0])
