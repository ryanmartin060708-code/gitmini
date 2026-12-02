from pathlib import Path

from gitmini.storage.object_store import ObjectStore
from gitmini.storage.serialization import read_json, write_json
from gitmini.utils.exceptions import RepositoryAlreadyExists, RepositoryNotFound, InvalidObject
from gitmini.utils.paths import branch_name


class Repository:
    """Locate and validate a gitmini repository without depending on an interface."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        self.meta = self.root / ".gitmini"
        if not self.meta.is_dir():
            raise RepositoryNotFound(f"No gitmini repository at {self.root}")
        if self.meta.is_symlink() or (hasattr(self.meta, "is_junction") and self.meta.is_junction()):
            raise InvalidObject("Repository metadata must not be a link")
        self.config = read_json(self.meta / "config.json")
        if not isinstance(self.config, dict) or self.config.get("version") != 1:
            raise InvalidObject("Unsupported repository format")
        self.objects = ObjectStore(self.meta / "objects")
        if not (self.meta / "state.json").is_file():
            raise InvalidObject("Missing repository state")

    @classmethod
    def discover(cls, start: Path | str = ".") -> "Repository":
        path = Path(start).resolve()
        for candidate in [path, *path.parents]:
            if (candidate / ".gitmini").exists():
                return cls(candidate)
        raise RepositoryNotFound("Not inside a gitmini repository; run gitmini init")

    @classmethod
    def init(cls, root: Path | str = ".", default_branch: str = "main") -> "Repository":
        root = Path(root).resolve()
        branch_name(default_branch)
        for parent in [root, *root.parents]:
            if (parent / ".gitmini").exists():
                raise RepositoryAlreadyExists("Repository already exists here or in a parent directory")
        if root.exists() and any(p.name == ".gitmini" for p in root.rglob(".gitmini")):
            raise RepositoryAlreadyExists("Cannot enclose an existing nested repository")
        root.mkdir(parents=True, exist_ok=True)
        meta = root / ".gitmini"
        meta.mkdir()
        (meta / "objects").mkdir()
        write_json(meta / "config.json", {"version": 1, "default_branch": default_branch})
        # One atomic state document prevents split HEAD/ref/index updates.
        write_json(meta / "state.json", {"head": {"branch": default_branch, "oid": None},
                   "branches": {default_branch: None}, "index": {}, "merge": None})
        return cls(root)
