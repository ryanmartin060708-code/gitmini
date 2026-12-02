import pytest

from gitmini.core.repository import Repository
from gitmini.core.engine import Engine
from gitmini.utils.exceptions import NothingToCommit, InvalidPath


@pytest.fixture
def engine(tmp_path):
    return Engine(Repository.init(tmp_path))


def write(engine, path, text):
    file = engine.repo.root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")


def test_selective_staging_and_complete_snapshots(engine):
    write(engine, "a.txt", "one")
    write(engine, "dir/b.txt", "two")
    assert len(engine.status()["untracked"]) == 2
    engine.add(["."])
    first = engine.commit("first")
    write(engine, "a.txt", "changed")
    write(engine, "dir/b.txt", "unstaged")
    engine.add(["a.txt"])
    second = engine.commit("second")
    assert engine.commit_object(second)["parents"] == [first]
    assert engine.snapshot(first)["dir/b.txt"] == engine.snapshot(second)["dir/b.txt"]
    assert engine.status()["unstaged"] == [{"path": "dir/b.txt", "status": "modified"}]
    assert len(engine.history()) == 2
    with pytest.raises(NothingToCommit):
        engine.commit("empty")


def test_delete_unstage_ignore(engine):
    write(engine, ".gitminiignore", "*.log\ncache/\n")
    write(engine, "ignored.log", "ignored")
    write(engine, "cache/data", "ignored")
    write(engine, "keep", "yes")
    engine.add(["."])
    engine.commit("initial")
    assert "ignored.log" not in engine.state()["index"]
    engine.remove("keep")
    assert {"path": "keep", "status": "deleted"} in engine.status()["staged"]
    engine.unstage(["keep"])
    assert {"path": "keep", "status": "deleted"} in engine.status()["unstaged"]
    with pytest.raises(InvalidPath):
        engine.add(["../escape"])
