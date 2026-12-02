import pytest

from gitmini.core.repository import Repository
from gitmini.utils.exceptions import InvalidObject, RepositoryAlreadyExists


def test_init_reopen_and_nested(tmp_path):
    repo = Repository.init(tmp_path)
    assert Repository.discover(tmp_path).root == repo.root
    with pytest.raises(RepositoryAlreadyExists):
        Repository.init(tmp_path / "nested")


def test_objects_are_deterministic_and_verified(tmp_path):
    store = Repository.init(tmp_path).objects
    oid = store.write("blob", b"hello\x00world")
    assert oid == store.write("blob", b"hello\x00world")
    assert store.read(oid, "blob") == b"hello\x00world"
    assert len(list(store.root.glob("*/*"))) == 1
    store.path(oid).write_bytes(b"corruption")
    with pytest.raises(InvalidObject):
        store.read(oid)
    with pytest.raises(InvalidObject):
        store.write("blob", b"hello\x00world")
