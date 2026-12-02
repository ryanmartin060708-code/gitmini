import os
from contextlib import contextmanager
from pathlib import Path
from collections.abc import Iterator

from gitmini.utils.exceptions import RepositoryBusy


@contextmanager
def repository_lock(metadata: Path) -> Iterator[None]:
    path = metadata / "LOCK"
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise RepositoryBusy("Repository is locked. If its owning process exited, inspect .gitmini/LOCK before removing it.") from exc
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(str(os.getpid()))
        yield
    finally:
        path.unlink(missing_ok=True)
