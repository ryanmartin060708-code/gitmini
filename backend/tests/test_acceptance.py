import pytest
from fastapi.testclient import TestClient

from gitmini.api.main import create_app
from gitmini.core.repository import Repository
from gitmini.core.service import Gitmini
from gitmini.storage.locking import repository_lock
from gitmini.utils.exceptions import RepositoryBusy, InvalidPath, InvalidObject


def test_full_acceptance_workflow(tmp_path):
    engine = Gitmini(Repository.init(tmp_path))
    for name in ("one", "two", "three"):
        (tmp_path / name).write_text(f"{name}\n")
    engine.add(["."])
    first = engine.commit("Three files")
    (tmp_path / "one").write_text("one updated\n")
    (tmp_path / "two").write_text("two updated\n")
    engine.add(["one"])
    second = engine.commit("Selective commit")
    assert engine.snapshot(first)["two"] == engine.snapshot(second)["two"]
    engine.create_branch("feature")
    engine.add(["two"])
    main = engine.commit("Main change")
    engine.checkout("feature")
    (tmp_path / "two").write_text("feature version\n")
    engine.add(["two"])
    feature = engine.commit("Feature change")
    engine.checkout("main")
    assert engine.merge("feature")["status"] == "conflicts"
    client = TestClient(create_app([tmp_path]), headers={"X-Gitmini-Client": "dashboard"})
    assert client.post("/api/conflicts/resolve", json={"path": "two", "choice": "manual", "content": "combined\n"}).status_code == 200
    merge = client.post("/api/commits", json={"message": "Resolve both changes"}).json()["result"]
    assert engine.commit_object(merge)["parents"] == [main, feature]
    graph = client.get("/api/graph").json()["result"]
    assert len(graph["nodes"]) == 5
    assert len([edge for edge in graph["edges"] if edge["source"] == merge]) == 2
    for node in graph["nodes"]:
        assert client.get(f"/api/commits/{node['id']}").status_code == 200
    engine.checkout(first)
    assert (tmp_path / "two").read_text() == "two\n"
    assert client.get("/api/status").json()["branch"] is None
    engine.checkout("main")
    assert (tmp_path / "two").read_text() == "combined\n"


def test_lock_and_failed_checkout_rollback(tmp_path, monkeypatch):
    engine = Gitmini(Repository.init(tmp_path))
    (tmp_path / "a").write_text("one")
    engine.add(["a"])
    engine.commit("one")
    engine.create_branch("other")
    (tmp_path / "a").write_text("two")
    engine.add(["a"])
    engine.commit("two")
    with repository_lock(engine.repo.meta):
        with pytest.raises(RepositoryBusy): engine.create_branch("blocked")
    original_save = engine.save
    calls = 0
    def fail_once(state):
        nonlocal calls
        calls += 1
        if calls == 1: raise OSError("Simulated failed metadata publish")
        original_save(state)
    monkeypatch.setattr(engine, "save", fail_once)
    with pytest.raises(OSError): engine.checkout("other")
    assert (tmp_path / "a").read_text() == "two"
    assert engine.status()["branch"] == "main"
    assert not (engine.repo.meta / "transaction.json").exists()


def test_interrupted_checkout_recovery(tmp_path):
    engine = Gitmini(Repository.init(tmp_path))
    (tmp_path / "a").write_text("base")
    engine.add(["a"])
    first = engine.commit("first")
    (tmp_path / "a").write_text("new")
    engine.add(["a"])
    engine.commit("new")
    # Simulate a crash after files changed, before state publication.
    engine.apply_snapshot(engine.snapshot(first), engine.state()["index"])
    with pytest.raises(RepositoryBusy): engine.add(["a"])
    reopened = Gitmini(Repository(tmp_path))
    reopened.recover()
    assert (tmp_path / "a").read_text() == "new"
    assert not reopened.status()["unstaged"]


@pytest.mark.parametrize("path", ["../escape", "/absolute", "C:/windows", ".gitmini/config.json", "nested/../../escape", "a:stream", "CON", "dir/../x"])
def test_unsafe_paths(tmp_path, path):
    engine = Gitmini(Repository.init(tmp_path))
    with pytest.raises(InvalidPath): engine.add([path])
