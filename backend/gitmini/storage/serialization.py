import json
import os
import tempfile
from pathlib import Path
from typing import Any

from gitmini.utils.exceptions import InvalidObject


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def atomic_write(path: Path, data: bytes) -> None:
    """Flush a sibling temporary file before atomically replacing metadata."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".tmp-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_bytes())
    except (ValueError, OSError) as exc:
        raise InvalidObject(f"Cannot read metadata: {path.name}") from exc


def write_json(path: Path, value: Any) -> None:
    atomic_write(path, canonical(value))
