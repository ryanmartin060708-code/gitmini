import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from gitmini.storage.serialization import canonical
from gitmini.utils.exceptions import InvalidObject, ObjectNotFound


class ObjectStore:
    """SHA-256 addressed immutable blobs, trees, and commits."""

    def __init__(self, root: Path):
        self.root = root

    @staticmethod
    def encode(kind: str, content: bytes) -> bytes:
        if kind not in {"blob", "tree", "commit"}:
            raise InvalidObject(f"Unknown object type: {kind}")
        return f"{kind} {len(content)}\0".encode() + content

    @classmethod
    def oid(cls, kind: str, content: bytes) -> str:
        return hashlib.sha256(cls.encode(kind, content)).hexdigest()

    def path(self, oid: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{64}", oid):
            raise InvalidObject("Object IDs must contain 64 lowercase hexadecimal characters")
        return self.root / oid[:2] / oid[2:]

    def exists(self, oid: str) -> bool:
        return self.path(oid).is_file()

    def write(self, kind: str, content: bytes) -> str:
        data = self.encode(kind, content)
        oid = hashlib.sha256(data).hexdigest()
        path = self.path(oid)
        if path.exists():
            self.read(oid, kind)
            return oid
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix=".object-", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                # A hard link publishes a complete file without overwriting a winner.
                os.link(name, path)
            except FileExistsError:
                self.read(oid, kind)
        finally:
            Path(name).unlink(missing_ok=True)
        return oid

    def read(self, oid: str, expected: str | None = None) -> bytes:
        path = self.path(oid)
        try:
            data = path.read_bytes()
        except FileNotFoundError as exc:
            raise ObjectNotFound(f"Missing object: {oid}") from exc
        if hashlib.sha256(data).hexdigest() != oid:
            raise InvalidObject(f"Object integrity check failed: {oid}")
        try:
            header, content = data.split(b"\0", 1)
            kind, size = header.decode().split(" ")
            if kind not in {"blob", "tree", "commit"} or int(size) != len(content):
                raise ValueError()
            if expected and kind != expected:
                raise ValueError()
        except (ValueError, UnicodeError) as exc:
            raise InvalidObject(f"Invalid object header/type: {oid}") from exc
        return content

    def write_json(self, kind: str, value: Any) -> str:
        return self.write(kind, canonical(value))

    def read_json(self, oid: str, kind: str) -> Any:
        try:
            return json.loads(self.read(oid, kind))
        except (ValueError, UnicodeError) as exc:
            raise InvalidObject(f"Invalid JSON object: {oid}") from exc
