import os

from gitmini.core.engine import locked
from gitmini.core.tree import Snapshot
from gitmini.storage.serialization import atomic_write, write_json, read_json
from gitmini.storage.locking import repository_lock
from gitmini.utils.exceptions import DirtyWorkingDirectory, InvalidReference, InvalidPath
from gitmini.utils.paths import branch_name, safe_path


class CheckoutOperations:
    def ensure_clean(self) -> None:
        status = self.status()
        if status["staged"] or status["unstaged"] or status["merging"]:
            raise DirtyWorkingDirectory("Commit or restore local changes and finish any merge first")

    def apply_snapshot(self, target: Snapshot, previous: Snapshot) -> None:
        """Preflight every object and path, preserving all untracked files."""
        contents = {}
        for path, entry in target.items():
            file = safe_path(self.repo.root, path)
            contents[path] = self.store.read(entry["oid"], "blob")
            if path not in previous and file.exists():
                raise DirtyWorkingDirectory(f"Untracked path would be overwritten: {path}")
            if file.is_dir():
                raise DirtyWorkingDirectory(f"Directory/file transition requires manual cleanup: {path}")
            for parent in file.parents:
                if parent == self.repo.root:
                    break
                if parent.exists() and not parent.is_dir():
                    raise DirtyWorkingDirectory(f"File blocks target directory: {path}")
        originals = {}
        for path in previous.keys() | target.keys():
            file = safe_path(self.repo.root, path)
            if file.exists() and not file.is_file():
                raise InvalidPath(f"Tracked path is not a regular file: {path}")
            originals[path] = (file.read_bytes(), file.stat().st_mode) if file.exists() else None
        write_json(self.repo.meta / "transaction.json", {
            "state": self.state(),
            "originals": {path: {"oid": self.store.write("blob", original[0]), "mode": original[1]} if original else None
                          for path, original in originals.items()},
        })
        try:
            for path in previous.keys() - target.keys():
                safe_path(self.repo.root, path).unlink(missing_ok=True)
            for path, data in contents.items():
                file = safe_path(self.repo.root, path)
                atomic_write(file, data)
                if os.name != "nt":
                    file.chmod(0o755 if target[path]["mode"] == "100755" else 0o644)
        except OSError:
            for path, original in originals.items():
                file = safe_path(self.repo.root, path)
                if original is None:
                    file.unlink(missing_ok=True)
                else:
                    atomic_write(file, original[0])
                    file.chmod(original[1])
            raise

    def rollback_transaction(self) -> None:
        journal = self.repo.meta / "transaction.json"
        data = read_json(journal)
        # Validate and load every backup before modifying any destination.
        backups = [(safe_path(self.repo.root, path), self.store.read(entry["oid"], "blob") if entry else None, entry)
                   for path, entry in data["originals"].items()]
        for file, content, entry in backups:
            if content is None:
                file.unlink(missing_ok=True)
            else:
                atomic_write(file, content)
                file.chmod(entry["mode"])
        self.save(data["state"])
        journal.unlink()

    def recover(self) -> dict:
        """Explicitly roll back a journal left by process interruption."""
        with repository_lock(self.repo.meta):
            if not (self.repo.meta / "transaction.json").exists():
                raise InvalidReference("No interrupted transaction to recover")
            self.rollback_transaction()
        return self.status()

    def branches(self) -> list[dict]:
        state = self.state()
        return [{"name": name, "id": oid, "current": name == state["head"]["branch"]}
                for name, oid in sorted(state["branches"].items())]

    @locked
    def create_branch(self, name: str) -> dict:
        name = branch_name(name)
        state = self.state()
        if any(b.lower() == name.lower() or b.startswith(name + "/") or name.startswith(b + "/") for b in state["branches"]):
            raise InvalidReference("Branch already exists or conflicts with another branch name")
        state["branches"][name] = self.head(state)
        self.save(state)
        return {"name": name, "id": self.head(state)}

    @locked
    def delete_branch(self, name: str) -> None:
        state = self.state()
        if name not in state["branches"] or name == state["head"]["branch"]:
            raise InvalidReference("Cannot delete the current branch or a missing branch")
        oid = state["branches"][name]
        reachable = {c["id"] for c in self.history()}
        if oid and oid not in reachable:
            raise InvalidReference("Branch has unmerged commits; merge it before deleting")
        del state["branches"][name]
        self.save(state)

    @locked
    def checkout(self, reference: str) -> dict:
        self.ensure_clean()
        state = self.state()
        is_branch = reference in state["branches"]
        oid = state["branches"][reference] if is_branch else self.resolve(reference)
        target = self.snapshot(oid)
        self.apply_snapshot(target, state["index"])
        state["index"] = target
        state["head"] = {"branch": reference if is_branch else None, "oid": None if is_branch else oid}
        self.save(state)
        return self.status()

    @locked
    def restore(self, path: str) -> dict:
        """Explicitly restore working content from the staging index."""
        state = self.state()
        file = safe_path(self.repo.root, path)
        if path not in state["index"]:
            raise InvalidPath("File is not in the staging index")
        data = self.store.read(state["index"][path]["oid"], "blob")
        atomic_write(file, data)
        if os.name != "nt":
            file.chmod(0o755 if state["index"][path]["mode"] == "100755" else 0o644)
        return self.status()
