from gitmini.core.diff import merge_text, text_content
from gitmini.core.engine import locked
from gitmini.storage.serialization import atomic_write
from gitmini.utils.exceptions import InvalidReference, MergeConflict, DirtyWorkingDirectory
from gitmini.utils.paths import safe_path


class MergeOperations:
    def ancestors(self, oid: str) -> set[str]:
        return {commit["id"] for commit in self.history([oid])}

    def merge_base(self, ours: str, theirs: str) -> str:
        common = self.ancestors(ours) & self.ancestors(theirs)
        if not common:
            raise InvalidReference("Cannot merge unrelated histories")
        # Remove common ancestors that are ancestors of another common candidate.
        obsolete = set()
        for oid in common:
            obsolete.update(self.ancestors(oid) - {oid})
        best = common - obsolete
        if len(best) != 1:
            raise InvalidReference("Multiple merge bases (criss-cross history) are not supported")
        return next(iter(best))

    @locked
    def merge(self, branch: str, author: str = "Local user") -> dict:
        self.ensure_clean()
        state = self.state()
        if branch not in state["branches"]:
            raise InvalidReference("Merge target must be a branch")
        ours, theirs = self.head(state), state["branches"][branch]
        if not theirs or (ours and theirs in self.ancestors(ours)):
            return {"status": "up-to-date", "conflicts": [], "id": ours}
        if not ours or ours in self.ancestors(theirs):
            target = self.snapshot(theirs)
            self.apply_snapshot(target, state["index"])
            state["index"] = target
            self.move_head(state, theirs)
            self.save(state)
            return {"status": "fast-forward", "conflicts": [], "id": theirs}
        base_id = self.merge_base(ours, theirs)
        base, left, right = self.snapshot(base_id), self.snapshot(ours), self.snapshot(theirs)
        target = {}
        conflicts = []
        for path in sorted(base.keys() | left.keys() | right.keys()):
            a, o, t = base.get(path), left.get(path), right.get(path)
            chosen = None
            conflict = False
            if o == t:
                chosen = o
            elif o == a:
                chosen = t
            elif t == a:
                chosen = o
            elif a and o and t:
                merged = merge_text(*(self.store.read(entry["oid"], "blob") for entry in (a, o, t)))
                mode = o["mode"] if o["mode"] == t["mode"] or t["mode"] == a["mode"] else t["mode"] if o["mode"] == a["mode"] else None
                if merged is not None and mode:
                    chosen = {"oid": self.store.write("blob", merged), "mode": mode}
                else:
                    conflict = True
            else:
                conflict = True
            if conflict:
                conflicts.append(path)
                chosen = o
                ours_data = self.store.read(o["oid"], "blob") if o else b""
                theirs_data = self.store.read(t["oid"], "blob") if t else b""
                if text_content(ours_data) is not None and text_content(theirs_data) is not None:
                    markers = b"<<<<<<< HEAD\n" + ours_data + (b"" if ours_data.endswith(b"\n") else b"\n") + b"=======\n" + theirs_data + (b"" if theirs_data.endswith(b"\n") else b"\n") + b">>>>>>> " + branch.encode() + b"\n"
                    chosen = {"oid": self.store.write("blob", markers), "mode": (o or t)["mode"]}
            if chosen:
                target[path] = chosen
        # Structural conflicts cannot safely be represented by flat marker files.
        for path in target:
            if any(path.startswith(p + "/") for p in target if p != path):
                raise MergeConflict("File/directory conflict: rename the conflicting path on one branch before merging")
        self.apply_snapshot(target, state["index"])
        state["index"] = target
        state["merge"] = {"ours": ours, "theirs": theirs, "base": base_id, "branch": branch,
                          "conflicts": conflicts, "written": target}
        self.save(state)
        if conflicts:
            return {"status": "conflicts", "conflicts": conflicts, "id": None}
        oid = self._commit(state, f"Merge {branch}", author)
        return {"status": "merged", "conflicts": [], "id": oid}

    def conflicts(self) -> list[dict]:
        state = self.state()
        if not state["merge"]:
            return []
        merge = state["merge"]
        snapshots = {name: self.snapshot(merge[name]) for name in ("base", "ours", "theirs")}
        return [{"path": path, **{name: self.blob_view(snapshot.get(path)) for name, snapshot in snapshots.items()}}
                for path in merge["conflicts"]]

    def blob_view(self, entry: dict | None) -> dict:
        if not entry:
            return {"content": None, "binary": False, "exists": False}
        text = text_content(self.store.read(entry["oid"], "blob"))
        return {"content": text, "binary": text is None, "exists": True}

    @locked
    def resolve_conflict(self, path: str, choice: str, content: str | None = None) -> dict:
        state = self.state()
        if not state["merge"] or path not in state["merge"]["conflicts"]:
            raise MergeConflict("Path is not an unresolved conflict")
        file = safe_path(self.repo.root, path)
        if choice in {"ours", "theirs"}:
            entry = self.snapshot(state["merge"][choice]).get(path)
            data = self.store.read(entry["oid"], "blob") if entry else None
        elif choice == "manual" and content is not None:
            data = content.encode("utf-8")
        elif choice == "delete":
            data = None
        else:
            raise MergeConflict("Choose ours, theirs, manual content, or delete")
        if data is None:
            file.unlink(missing_ok=True)
            state["index"].pop(path, None)
        else:
            atomic_write(file, data)
            state["index"][path] = self.worktree.entry(path, write=True)
        state["merge"]["conflicts"].remove(path)
        self.save(state)
        return self.status()

    @locked
    def abort_merge(self) -> dict:
        state = self.state()
        if not state["merge"]:
            raise MergeConflict("No merge is in progress")
        # Preserve edits made after merge began in immutable recovery objects.
        backup = {p: self.worktree.entry(p, write=True) for p in self.worktree.files(state["index"]) if p in state["index"] or p in state["merge"]["written"]}
        from gitmini.storage.serialization import write_json
        write_json(self.repo.meta / "merge-abort-backup.json", backup)
        target = self.snapshot(state["merge"]["ours"])
        previous = {**state["merge"]["written"], **state["index"]}
        self.apply_snapshot(target, previous)
        state["index"], state["merge"] = target, None
        self.save(state)
        return self.status()
