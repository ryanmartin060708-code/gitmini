import re
from pathlib import Path, PurePosixPath

from gitmini.utils.exceptions import InvalidPath, InvalidReference

RESERVED = {".gitmini", ".git"}


def safe_path(root: Path, value: str, allow_root: bool = False) -> Path:
    """Reject traversal, metadata, symlinks, junctions and Windows device names."""
    value = value.replace("\\", "/")
    parts = PurePosixPath(value).parts
    if not value or value.startswith("/") or ":" in value or ".." in parts:
        raise InvalidPath(f"Unsafe repository path: {value}")
    for part in parts:
        if (part.lower() in RESERVED or part.endswith((".", " "))
                or re.search(r'[<>"|?*\x00-\x1f]', part)
                or re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?", part)):
            raise InvalidPath(f"Reserved or invalid path: {value}")
    path = root.joinpath(*parts)
    for parent in [path, *path.parents]:
        if parent == root:
            break
        if parent.is_symlink() or (hasattr(parent, "is_junction") and parent.is_junction()):
            raise InvalidPath(f"Links are not supported: {value}")
    if not path.resolve().is_relative_to(root.resolve()) or (path == root and not allow_root):
        raise InvalidPath(f"Path is outside the repository: {value}")
    return path


def branch_name(name: str) -> str:
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", name)
            or any(p in {"", ".", ".."} or p.endswith((".", ".lock")) for p in name.split("/"))
            or ".." in name or name == "HEAD" or re.fullmatch(r"[0-9a-f]{64}", name)):
        raise InvalidReference(f"Invalid branch name: {name}")
    safe_path(Path.cwd(), name)
    return name
