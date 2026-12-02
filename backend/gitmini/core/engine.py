from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
import re
from typing import Callable

from gitmini.core.repository import Repository
from gitmini.core.tree import Snapshot, build_tree, flatten_tree
from gitmini.core.worktree import Worktree
from gitmini.storage.locking import repository_lock
from gitmini.storage.serialization import read_json, write_json
from gitmini.utils.exceptions import InvalidObject, InvalidPath, InvalidReference, NothingToCommit, MergeConflict, RepositoryBusy
from gitmini.utils.paths import safe_path


def locked(method: Callable) -> Callable:
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        with repository_lock(self.repo.meta):
            journal = self.repo.meta / "transaction.json"
            if journal.exists():
                raise RepositoryBusy("Interrupted working-tree operation: run gitmini recover before making changes")
            try:
                result = method(self, *args, **kwargs)
            except Exception:
                if journal.exists():
                    self.rollback_transaction()
                raise
            journal.unlink(missing_ok=True)
            return result
    return wrapper


class Engine:
    """The shared application service for CLI and HTTP operations."""

    def __init__(self, repository: Repository):
        self.repo = repository
        self.store = repository.objects
        self.worktree = Worktree(repository.root, self.store)

    def state(self) -> dict:
        state = read_json(self.repo.meta / "state.json")
        if not isinstance(state, dict) or not {"head", "branches", "index", "merge"} <= state.keys():
            raise InvalidObject("Malformed repository state")
        return state

    def save(self, state: dict) -> None:
        write_json(self.repo.meta / "state.json", state)

    def head(self, state: dict | None = None) -> str | None:
        state = state or self.state()
        head = state["head"]
        return state["branches"].get(head["branch"]) if head["branch"] else head["oid"]

    def resolve(self, reference: str) -> str:
        state = self.state()
        oid = self.head(state) if reference == "HEAD" else state["branches"].get(reference, reference)
        if not oid:
            raise InvalidReference(f"No commit at {reference}")
        if not isinstance(oid, str) or not re.fullmatch(r"[0-9a-f]{64}", oid):
            raise InvalidReference(f"Unknown branch or invalid full commit ID: {reference}")
        self.commit_object(oid)
        return oid

    def commit_object(self, oid: str) -> dict:
        commit = self.store.read_json(oid, "commit")
        if not isinstance(commit, dict) or not {"tree", "parents", "message", "author", "timestamp"} <= commit.keys():
            raise InvalidObject("Malformed commit")
        return commit

    def snapshot(self, oid: str | None) -> Snapshot:
        return flatten_tree(self.store, self.commit_object(oid)["tree"]) if oid else {}

    @staticmethod
    def changes(before: Snapshot, after: Snapshot) -> list[dict]:
        return [{"path": path, "status": "added" if path not in before else "deleted" if path not in after else "modified"}
                for path in sorted(before.keys() | after.keys()) if before.get(path) != after.get(path)]

    def status(self) -> dict:
        state = self.state()
        index = state["index"]
        files = self.worktree.files(index)
        working = {p: self.worktree.entry(p) for p in files if p in index}
        return {"branch": state["head"]["branch"], "head": self.head(state),
                "staged": self.changes(self.snapshot(self.head(state)), index),
                "unstaged": self.changes(index, working),
                "untracked": [p for p in files if p not in index],
                "conflicts": state["merge"]["conflicts"] if state["merge"] else [],
                "merging": bool(state["merge"]),
                "merge_source": state["merge"]["branch"] if state["merge"] else None}

    @locked
    def add(self, paths: list[str]) -> dict:
        state = self.state()
        index = state["index"]
        files = set(self.worktree.files(index))
        for value in paths:
            target = safe_path(self.repo.root, value, allow_root=True)
            relative = target.relative_to(self.repo.root).as_posix()
            conflicted = set(state["merge"]["conflicts"]) if state["merge"] else set()
            selected = {p for p in files | index.keys() | conflicted if relative == "." or p == relative or p.startswith(relative + "/")}
            if not selected:
                raise InvalidPath(f"No non-ignored files match: {value}")
            for path in selected:
                if path in files:
                    index[path] = self.worktree.entry(path, write=True)
                else:
                    index.pop(path, None)
                if state["merge"] and path in state["merge"]["conflicts"]:
                    state["merge"]["conflicts"].remove(path)
        self.save(state)
        return self.status()

    @locked
    def unstage(self, paths: list[str]) -> dict:
        state = self.state()
        head = self.snapshot(self.head(state))
        for path in paths:
            safe_path(self.repo.root, path)
            if path in head:
                state["index"][path] = head[path]
            else:
                state["index"].pop(path, None)
        self.save(state)
        return self.status()

    @locked
    def remove(self, path: str) -> dict:
        state = self.state()
        target = safe_path(self.repo.root, path)
        if path not in state["index"]:
            raise InvalidPath("File is not tracked")
        head = self.snapshot(self.head(state))
        if state["index"].get(path) != head.get(path) or (target.exists() and self.worktree.entry(path) != state["index"][path]):
            raise InvalidPath("File has local changes; stage a deletion manually to preserve your intent")
        target.unlink(missing_ok=True)
        del state["index"][path]
        self.save(state)
        return self.status()

    def _commit(self, state: dict, message: str, author: str, parents: list[str] | None = None) -> str:
        if not message.strip() or not author.strip():
            raise NothingToCommit("Commit message and author cannot be empty")
        if state["merge"] and state["merge"]["conflicts"]:
            raise MergeConflict("Resolve and stage all conflicts before committing")
        head = self.head(state)
        if not state["merge"] and state["index"] == self.snapshot(head):
            raise NothingToCommit("No staged changes")
        parents = parents if parents is not None else ([head] if head else [])
        if state["merge"] and state["merge"]["theirs"] not in parents:
            parents.append(state["merge"]["theirs"])
        tree = build_tree(self.store, state["index"])
        oid = self.store.write_json("commit", {"tree": tree, "parents": parents,
            "message": message.strip(), "author": author.strip(), "timestamp": datetime.now(timezone.utc).isoformat()})
        self.move_head(state, oid)
        state["merge"] = None
        self.save(state)
        return oid

    @locked
    def commit(self, message: str, author: str = "Local user") -> str:
        return self._commit(self.state(), message, author)

    @staticmethod
    def move_head(state: dict, oid: str) -> None:
        if state["head"]["branch"]:
            state["branches"][state["head"]["branch"]] = oid
        else:
            state["head"]["oid"] = oid

    def history(self, starts: list[str] | None = None) -> list[dict]:
        pending = list(starts if starts is not None else filter(None, [self.head()]))
        seen = {}
        while pending:
            oid = pending.pop()
            if oid in seen:
                continue
            commit = self.commit_object(oid)
            seen[oid] = {"id": oid, **commit}
            pending.extend(commit["parents"])
        # Kahn traversal: children always precede their parents, even with clock skew.
        children = {oid: 0 for oid in seen}
        for commit in seen.values():
            for parent in commit["parents"]:
                children[parent] += 1
        ready = [oid for oid, count in children.items() if count == 0]
        result = []
        while ready:
            ready.sort(key=lambda oid: (seen[oid]["timestamp"], oid))
            oid = ready.pop()
            result.append(seen[oid])
            for parent in seen[oid]["parents"]:
                children[parent] -= 1
                if children[parent] == 0:
                    ready.append(parent)
        if len(result) != len(seen):
            raise InvalidObject("Commit graph contains a cycle")
        return result
