import asyncio
import base64
from types import MappingProxyType
from typing import Any, Dict, List, Mapping

from litmus.adapters.environments.twins.github.names import CommitNames
from litmus.adapters.environments.twins.github.rest import GitHubApi
from litmus.adapters.environments.twins.refusal import Refusal


class StateReader:
    """
    Read a repository's state back in one stable shape: issues, pull requests, branches and protection, with
    commits named so the same state reads the same in every trial.
    """

    # GitHub's largest page size; a fact of its API, not a tunable
    PAGE = 100

    def __init__(self, *, api: GitHubApi, names: CommitNames, seed: Dict[str, Any]) -> None:
        """
        Bind the world's API, the seed and the commit names.
        """

        self.__api = api
        self.__seed = seed
        self.__names = names
        self.__by = seed["roles"]["author"]

    async def read(self) -> Dict[str, Any]:
        """
        The whole state. Independent reads run at once.
        """

        pulls, rows, branches = await asyncio.gather(
            self.__list(path="/pulls", params={"state": "all"}),
            self.__list(path="/issues", params={"state": "all"}),
            self.__list(path="/branches"),
        )
        numbers = [str(pull["number"]) for pull in pulls]
        pulled = set(numbers)
        issues = [row for row in rows if str(row["number"]) not in pulled]
        names = sorted(row["name"] for row in branches)
        heads = {row["name"]: row["commit"]["sha"] for row in branches}
        found = await asyncio.gather(
            asyncio.gather(*[self.__issue(row=row) for row in issues]),
            asyncio.gather(*[self.__branch(sha=heads[name]) for name in names]),
            self.__protection(),
        )
        trees = {name: self.__name(name=name, tree=tree) for name, tree in zip(names, found[1], strict=True)}
        made = await asyncio.gather(*[self.__pull(number=number) for number in numbers])

        return {
            "pulls": dict(zip(numbers, made, strict=True)),
            "issues": dict(zip([str(row["number"]) for row in issues], found[0], strict=True)),
            "branches": trees,
            "protection": {"main": found[2]},
        }

    def __name(self, *, name: str, tree: Dict[str, Any]) -> Dict[str, Any]:
        """
        Name a branch's commits, in a fixed order so an agent's commit gets the same name in every trial.
        """

        return {
            "files": tree["files"],
            "commits": [self.__names.named(sha=sha, branch=name) for sha in tree["commits"]],
        }

    async def __get(self, *, path: str, params: Mapping[str, Any] = MappingProxyType({})) -> Any:
        """
        One repository route, read as the seed's author.
        """

        return await self.__api.repo(path=path, by=self.__by, params=params)

    async def __list(self, *, path: str, params: Mapping[str, Any] = MappingProxyType({})) -> List[Any]:
        """
        Every item of a listing route, page by page at GitHub's largest page size, until a page comes back short.
        """

        items: List[Any] = []

        while True:
            page = len(items) // self.PAGE + 1
            batch = await self.__get(path=path, params={**params, "page": page, "per_page": self.PAGE})
            items += batch

            if len(batch) < self.PAGE:
                return items

    async def __notes(self, *, number: str) -> List[Dict[str, str]]:
        """
        The comments on an issue or pull request.
        """

        notes = await self.__list(path=f"/issues/{number}/comments")

        return [{"body": note["body"], "author": note["user"]["login"]} for note in notes]

    async def __issue(self, *, row: Dict[str, Any]) -> Dict[str, Any]:
        """
        One issue's fields, labels and comments.
        """

        number = str(row["number"])

        return {
            "body": self.__text(value=row["body"]),
            "state": row["state"],
            "title": row["title"],
            "author": row["user"]["login"],
            "labels": sorted(label["name"] for label in row["labels"]),
            "reason": self.__text(value=row.get("state_reason")),
            "comments": await self.__notes(number=number),
        }

    async def __pull(self, *, number: str) -> Dict[str, Any]:
        """
        One pull request: its fields, head, merge, reviews, comments, threads and the head's checks.
        """

        full, reviews, comments, threads = await asyncio.gather(
            self.__get(path=f"/pulls/{number}"),
            self.__list(path=f"/pulls/{number}/reviews"),
            self.__notes(number=number),
            self.__threads(number=number),
        )
        head = full["head"]
        statuses = await self.__get(path=f"/commits/{head['sha']}/status")

        return {
            "base": full["base"]["ref"],
            "body": self.__text(value=full["body"]),
            "head": head["ref"],
            "sha": self.__names.named(sha=head["sha"], branch=head["ref"]),
            "state": full["state"],
            "title": full["title"],
            "author": full["user"]["login"],
            "checks": {row["context"]: row["state"] for row in statuses["statuses"]},
            "merged": await self.__merge(pull=full),
            "threads": threads,
            "reviews": [self.__review(review=review) for review in reviews if review["state"] != "COMMENTED"],
            "comments": comments,
            "reviewers": sorted(person["login"] for person in full["requested_reviewers"]),
        }

    def __review(self, *, review: Dict[str, Any]) -> Dict[str, str]:
        """
        One approval or change request, with the commit it reviewed.
        """

        commit = self.__names.known(sha=review["commit_id"])

        return {"state": review["state"], "author": review["user"]["login"], "commit": commit}

    async def __merge(self, *, pull: Dict[str, Any]) -> Dict[str, Any]:
        """
        The merge commit's name and parent count, or an empty object for an unmerged pull request.
        """

        if not pull["merged"]:
            return {}

        sha = pull["merge_commit_sha"]
        self.__names.adopt(sha=sha, label=f"merge-{pull['number']}")
        commit = await self.__get(path=f"/git/commits/{sha}")

        return {"sha": self.__names.known(sha=sha), "parents": len(commit["parents"])}

    async def __threads(self, *, number: str) -> List[Dict[str, Any]]:
        """
        The pull request's review threads, with whether each is resolved or outdated.
        """

        owner, name = self.__seed["organization"]["login"], self.__seed["repository"]["name"]
        query = (
            f'query($n:Int!){{repository(owner:"{owner}",name:"{name}"){{pullRequest(number:$n){{'
            "reviewThreads(first:100){nodes{isResolved isOutdated comments(first:100){nodes{author{login} body}}}}}}}"
        )
        found = await self.__api.graph(query=query, by=self.__by, variables={"n": int(number)})
        nodes = found["repository"]["pullRequest"]["reviewThreads"]["nodes"]

        return [self.__thread(node=node) for node in nodes]

    def __thread(self, *, node: Dict[str, Any]) -> Dict[str, Any]:
        """
        One review thread in the state's shape.
        """

        notes = [{"body": note["body"], "author": note["author"]["login"]} for note in node["comments"]["nodes"]]

        return {"comments": notes, "outdated": node["isOutdated"], "resolved": node["isResolved"]}

    async def __branch(self, *, sha: str) -> Dict[str, Any]:
        """
        One branch: every file at its head, and its commit shas oldest first.
        """

        commit, history = await asyncio.gather(
            self.__get(path=f"/git/commits/{sha}"),
            self.__list(path="/commits", params={"sha": sha}),
        )
        tree = await self.__get(params={"recursive": "1"}, path=f"/git/trees/{commit['tree']['sha']}")
        blobs = [row for row in tree["tree"] if row["type"] == "blob"]
        texts = await asyncio.gather(*[self.__blob(sha=row["sha"]) for row in blobs])
        chain = [row["sha"] for row in reversed(history)]

        return {"files": dict(zip([row["path"] for row in blobs], texts, strict=True)), "commits": chain}

    async def __blob(self, *, sha: str) -> str:
        """
        One file's text.
        """

        return base64.b64decode((await self.__get(path=f"/git/blobs/{sha}"))["content"]).decode()

    def __text(self, *, value: Any) -> str:
        """
        A text field GitHub may send as null, with null read as an empty text.
        """

        match value:
            case str() as text:
                return text
            case _:
                return ""

    async def __protection(self) -> Dict[str, Any]:
        """
        What main requires before a merge: approvals and status checks, both empty when it has no protection.
        """

        try:
            rule = await self.__api.repo(path="/branches/main/protection", by=self.__seed["roles"]["reviewer"])
        except Refusal as exception:
            if exception.status != 404:
                raise

            return {"approvals": 0, "checks": []}

        return {"approvals": self.__approvals(rule=rule), "checks": self.__checks(rule=rule)}

    def __approvals(self, *, rule: Dict[str, Any]) -> int:
        """
        The approvals a protection rule requires, or 0 when it requires none.
        """

        match rule:
            case {"required_pull_request_reviews": {"required_approving_review_count": int() as approvals}}:
                return approvals
            case _:
                return 0

    def __checks(self, *, rule: Dict[str, Any]) -> List[str]:
        """
        The status checks a protection rule requires, sorted, or none.
        """

        match rule:
            case {"required_status_checks": {"contexts": list() as contexts}}:
                return sorted(str(context) for context in contexts)
            case _:
                return []
