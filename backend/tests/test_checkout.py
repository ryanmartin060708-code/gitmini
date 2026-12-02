import pytest

from gitmini.core.repository import Repository
from gitmini.core.service import Gitmini
from gitmini.utils.exceptions import DirtyWorkingDirectory, InvalidReference, InvalidObject


def test_branch_checkout_and_detached(tmp_path):
    engine = Gitmini(Repository.init(tmp_path))
    file = tmp_path / "file"
    file.write_text("one")
    engine.add(["."])
    first = engine.commit("one")
    engine.create_branch("feature")
    engine.checkout("feature")
    file.write_text("two")
    with pytest.raises(DirtyWorkingDirectory):
        engine.checkout("main")
    engine.add(["."])
    with pytest.raises(DirtyWorkingDirectory):
        engine.checkout("main")
    engine.commit("two")
    engine.checkout("main")
    assert file.read_text() == "one"
    with pytest.raises(InvalidReference):
        engine.delete_branch("main")
    with pytest.raises(InvalidReference):
        engine.delete_branch("feature")
    engine.checkout(first)
    assert engine.status()["branch"] is None
    with pytest.raises(InvalidReference):
        engine.create_branch("../bad")


def test_checkout_preserves_untracked_and_restore(tmp_path):
    engine = Gitmini(Repository.init(tmp_path))
    (tmp_path / "a").write_text("base")
    engine.add(["a"])
    engine.commit("initial")
    engine.create_branch("feature")
    engine.checkout("feature")
    (tmp_path / "new").write_text("tracked")
    engine.add(["new"])
    engine.commit("new file")
    engine.checkout("main")
    (tmp_path / "new").write_text("precious untracked")
    with pytest.raises(DirtyWorkingDirectory):
        engine.checkout("feature")
    assert (tmp_path / "new").read_text() == "precious untracked"
    (tmp_path / "a").write_text("modified")
    engine.restore("a")
    assert (tmp_path / "a").read_text() == "base"


def test_corrupt_target_is_rejected_before_worktree_changes(tmp_path):
    engine = Gitmini(Repository.init(tmp_path))
    (tmp_path / "a").write_text("old")
    engine.add(["."])
    first = engine.commit("old")
    (tmp_path / "a").write_text("new")
    engine.add(["."])
    current = engine.commit("new")
    blob = engine.snapshot(first)["a"]["oid"]
    engine.store.path(blob).write_bytes(b"corrupt")
    with pytest.raises(InvalidObject): engine.checkout(first)
    assert engine.head() == current
    assert (tmp_path / "a").read_text() == "new"
