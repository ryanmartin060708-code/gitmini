import fnmatch
import os
from pathlib import Path

from gitmini.core.tree import Snapshot
from gitmini.storage.object_store import ObjectStore
from gitmini.utils.paths import RESERVED, safe_path


class Worktree:
    def __init__(self, root: Path, store: ObjectStore):
        self.root, self.store = root, store

    def files(self, tracked: Snapshot) -> list[str]:
        ignore = self.root / ".gitminiignore"
        patterns = ignore.read_text(encoding="utf-8").splitlines() if ignore.is_file() else []
        patterns = [p.strip() for p in patterns if p.strip() and not p.startswith("#")]
        result = []
        for directory, dirs, files in os.walk(self.root, followlinks=False):
            dirs[:] = [d for d in dirs if d.lower() not in RESERVED
                       and not (Path(directory) / d).is_symlink()
                       and not (hasattr(Path(directory) / d, "is_junction") and (Path(directory) / d).is_junction())]
            for name in files:
                path = (Path(directory) / name).relative_to(self.root).as_posix()
                ignored = any(fnmatch.fnmatchcase(path, p.rstrip("/"))
                              or any(fnmatch.fnmatchcase(part, p.rstrip("/")) for part in path.split("/"))
                              or path.startswith(p.rstrip("/") + "/") for p in patterns)
                if path not in tracked and ignored:
                    continue
                safe_path(self.root, path)
                result.append(path)
        return sorted(result)

    def entry(self, path: str, write: bool = False) -> dict[str, str]:
        target = safe_path(self.root, path)
        data = target.read_bytes()
        mode = "100755" if os.name != "nt" and target.stat().st_mode & 0o111 else "100644"
        oid = self.store.write("blob", data) if write else self.store.oid("blob", data)
        return {"oid": oid, "mode": mode}
