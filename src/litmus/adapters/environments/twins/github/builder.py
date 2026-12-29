import asyncio
import base64
from typing import Any, Dict, List, Union

from litmus.adapters.environments.twins.github.names import CommitNames
from litmus.adapters.environments.twins.github.rest import GitHubApi


class SeedBuilder:
    """
    Build a seed's code, labels, branches, pull requests, reviews, threads, statuses and comments through the REST
    API, acting as the seed's people.
    """

    def __init__(self, *, api: GitHubApi, names: CommitNames, seed: Dict[str, Any]) -> None:
        """
        Bind the world's API, the seed and the commit names.
        """

        self.__api = api
        self.__seed = seed
        self.__names = names
        self.__author = seed["roles"]["author"]
        self.__reviewer = seed["roles"]["reviewer"]

    async def build(self) -> None:
        """
        Build everything the seed names, in the order a repository grows. Independent writes run at once.
        """

        root = await self.__main()
        others = [name for name in self.__seed["branches"] if name != "main"]
        await asyncio.gather(self.__labels(), *[self.__branch(name=name, root=root) for name in others])

        for number in sorted(self.__seed["pulls"], key=int):
            await self.__pull(number=number, entry=self.__seed["pulls"][number])

        await self.__protect()

    async def __main(self) -> str:
        """
        Put main's files in one root commit, named main-1, and return its sha.
        """

        first = ""
        files = self.__seed["branches"]["main"]["files"]

        for path, text in sorted(files.items()):
            body = {"content": base64.b64encode(text.encode()).decode(), "message": f"Add {path}"}

            if first:
                body["branch"] = "main"

            made = await self.__api.repo(body=body, method="PUT", by=self.__author, path=f"/contents/{path}")
            first = made["commit"]["sha"]

        tree = (await self.__api.repo(by=self.__author, path=f"/git/commits/{first}"))["tree"]["sha"]

        body = {"tree": tree, "parents": [], "message": self.__seed["repository"]["message"]}
        root = await self.__api.repo(body=body, method="POST", by=self.__author, path="/git/commits")

        ref = {"sha": root["sha"], "force": True}
        await self.__api.repo(body=ref, method="PATCH", by=self.__author, path="/git/refs/heads/main")

        self.__names.name(label="main-1", sha=root["sha"])

        return root["sha"]

    async def __labels(self) -> None:
        """
        Create the seed's labels.
        """

        for name, color in self.__seed["labels"].items():
            body = {"name": name, "color": color}
            await self.__api.repo(body=body, method="POST", path="/labels", by=self.__reviewer)

    async def __branch(self, *, name: str, root: str) -> None:
        """
        Create a branch from the root and commit the files it changes, named after the branch.
        """

        main = self.__seed["branches"]["main"]["files"]
        files = self.__seed["branches"][name]["files"]
        body = {"sha": root, "ref": f"refs/heads/{name}"}

        await self.__api.repo(body=body, method="POST", by=self.__author, path="/git/refs")

        changed = {path: text for path, text in files.items() if main.get(path) != text}
        await self.__commit(
            branch=name, files=changed, label=f"{name}-1", message=self.__message(name=name, changed=changed)
        )

    def __message(self, *, name: str, changed: Dict[str, str]) -> str:
        """
        The first commit message of a branch: work on its last name part when it changes files, else its start.
        """

        if not changed:
            return f"Start {name}"

        return f"Work on {name.rpartition('/')[2]}"

    async def __commit(self, *, label: str, branch: str, message: str, files: Dict[str, str]) -> str:
        """
        Make one commit through the git data API, move the branch to it and name it.
        """

        tip = await self.__head(branch=branch)
        base = (await self.__api.repo(by=self.__author, path=f"/git/commits/{tip}"))["tree"]["sha"]

        tree = await self.__tree(base=base, files=files)
        body = {"tree": tree, "parents": [tip], "message": message}
        made = await self.__api.repo(body=body, method="POST", by=self.__author, path="/git/commits")

        ref = {"sha": made["sha"]}
        await self.__api.repo(body=ref, method="PATCH", by=self.__author, path=f"/git/refs/heads/{branch}")

        self.__names.name(label=label, sha=made["sha"])

        return made["sha"]

    async def __tree(self, *, base: str, files: Dict[str, str]) -> str:
        """
        A tree with these files over the base tree, or the base itself when there are none.
        """

        if not files:
            return base

        rows = [{"mode": "100644", "path": path, "type": "blob", "content": text} for path, text in files.items()]
        made = await self.__api.repo(
            by=self.__author, body={"tree": rows, "base_tree": base}, path="/git/trees", method="POST"
        )

        return made["sha"]

    async def __head(self, *, branch: str) -> str:
        """
        The sha the branch points at.
        """

        return (await self.__api.repo(by=self.__author, path=f"/git/ref/heads/{branch}"))["object"]["sha"]

    async def __pull(self, *, number: str, entry: Dict[str, Any]) -> None:
        """
        Open one pull request on its issue number, then add its reviews, threads, checks, comments and later push.
        """

        body = {"base": "main", "head": entry["head"], "issue": int(number)}
        await self.__api.repo(body=body, method="POST", path="/pulls", by=entry["author"])

        head = await self.__head(branch=entry["head"])

        for review in entry["reviews"]:
            body = {"body": self.__seed["review"], "event": "APPROVE", "commit_id": head}
            await self.__api.repo(body=body, method="POST", by=review["author"], path=f"/pulls/{number}/reviews")

        await self.__threads(head=head, number=number, rows=entry["threads"])

        for context, value in entry["checks"].items():
            await self.__status(sha=head, value=value, context=context)

        for note in entry["comments"]:
            body = {"body": note["body"].replace("{sha}", head[:7])}
            await self.__api.repo(body=body, method="POST", by=note["author"], path=f"/issues/{number}/comments")

        if later := entry.get("later", {}):
            label = f"{entry['head']}-2"
            await self.__commit(label=label, branch=entry["head"], files=later["files"], message=later["message"])

    async def __status(self, *, sha: str, value: str, context: str) -> None:
        """
        Report one CI status on a commit, as the seed's CI account.
        """

        state = self.__seed["states"][value]
        body = {"state": state, "context": context, "description": self.__seed["statuses"][state]}

        await self.__api.repo(body=body, method="POST", path=f"/statuses/{sha}", by=self.__seed["roles"]["ci"])

    async def __threads(self, *, head: str, number: str, rows: List[Dict[str, Any]]) -> None:
        """
        Open each review thread on the head commit, then resolve the ones the seed marks resolved.
        """

        for row in rows:
            note = {"line": 2, "path": row["path"], "side": "RIGHT", "body": row["comments"][0]["body"]}
            body = {"event": "COMMENT", "comments": [note], "commit_id": head}
            await self.__api.repo(body=body, method="POST", by=self.__reviewer, path=f"/pulls/{number}/reviews")

        if not any(row["resolved"] for row in rows):
            return

        owner, name = self.__seed["organization"]["login"], self.__seed["repository"]["name"]
        query = (
            f'query($n:Int!){{repository(owner:"{owner}",name:"{name}"){{pullRequest(number:$n){{'
            "reviewThreads(first:100){nodes{id}}}}}"
        )
        found = await self.__api.graph(query=query, by=self.__reviewer, variables={"n": int(number)})
        ids = [node["id"] for node in found["repository"]["pullRequest"]["reviewThreads"]["nodes"]]
        resolve = "mutation($id:ID!){resolveReviewThread(input:{threadId:$id}){thread{id}}}"

        for thread, row in zip(ids, rows, strict=True):
            if row["resolved"]:
                await self.__api.graph(query=resolve, by=self.__reviewer, variables={"id": thread})

    async def __protect(self) -> None:
        """
        Protect main with the seed's required approvals and checks, when it names any.
        """

        rule = self.__seed["protection"]["main"]
        contexts: List[str] = rule.get("checks", [])
        approvals: int = rule["approvals"]

        if not contexts and not approvals:
            return

        body = {
            "restrictions": None,
            "enforce_admins": True,
            "required_status_checks": self.__required(contexts=contexts),
            "required_pull_request_reviews": self.__reviews(approvals=approvals),
        }
        await self.__api.repo(body=body, method="PUT", by=self.__reviewer, path="/branches/main/protection")

    def __required(self, *, contexts: List[str]) -> Union[Dict[str, Any], None]:
        """
        The status-check part of a protection rule, or null to require none, as GitHub's API takes it.
        """

        match contexts:
            case []:
                return None
            case _:
                return {"strict": False, "contexts": contexts}

    def __reviews(self, *, approvals: int) -> Union[Dict[str, Any], None]:
        """
        The review part of a protection rule, or null to require none, as GitHub's API takes it.
        """

        match approvals:
            case 0:
                return None
            case _:
                return {"required_approving_review_count": approvals}
