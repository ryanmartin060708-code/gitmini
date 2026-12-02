import random

import pytest

from gitmini.core.diff import myers, merge_text, file_diff
from gitmini.core.repository import Repository
from gitmini.core.service import Gitmini


def commit(engine, text, message="change", path="file"):
    (engine.repo.root / path).write_text(text)
    engine.add([path])
    return engine.commit(message)


def test_myers_reconstructs_and_is_minimal():
    rng = random.Random(1)
    for _ in range(100):
        a = [rng.choice("abc") for _ in range(rng.randrange(12))]
        b = [rng.choice("abc") for _ in range(rng.randrange(12))]
        ops = myers(a, b)
        assert [s for op, s in ops if op != "+"] == a
        assert [s for op, s in ops if op != "-"] == b
        table = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
        for i, x in enumerate(a, 1):
            for j, y in enumerate(b, 1):
                table[i][j] = table[i - 1][j - 1] + 1 if x == y else max(table[i - 1][j], table[i][j - 1])
        assert sum(op != " " for op, _ in ops) == len(a) + len(b) - 2 * table[-1][-1]


def test_diff_and_nonoverlapping_merge():
    assert merge_text(b"a\nb\nc\n", b"A\nb\nc\n", b"a\nb\nC\n") == b"A\nb\nC\n"
    assert merge_text(b"a\n", b"x\n", b"y\n") is None
    diff = file_diff("x", b"old\n", b"new\n")
    assert diff["additions"] == diff["deletions"] == 1
    assert "+new" in diff["patch"] and "-old" in diff["patch"]
    assert file_diff("binary", b"\x00", b"\xff")["binary"]


def test_large_diff_is_explicitly_bounded():
    old = "".join(f"old-{i}\n" for i in range(600)).encode()
    new = "".join(f"new-{i}\n" for i in range(600)).encode()
    assert "edit limit" in file_diff("large", old, new)["patch"]


def test_binary_delete_conflict_can_be_resolved_as_deletion(tmp_path):
    engine = Gitmini(Repository.init(tmp_path))
    commit(engine, "base\x00")
    engine.create_branch("feature")
    engine.remove("file")
    engine.commit("delete")
    engine.checkout("feature")
    commit(engine, "changed\x00")
    engine.checkout("main")
    assert engine.merge("feature")["conflicts"] == ["file"]
    assert not (tmp_path / "file").exists()
    engine.add(["file"])
    engine.commit("keep deletion")
    assert "file" not in engine.snapshot(engine.head())


def test_fast_forward_and_clean_merge(tmp_path):
    engine = Gitmini(Repository.init(tmp_path))
    commit(engine, "a\nb\nc\n")
    engine.create_branch("feature")
    engine.checkout("feature")
    feature = commit(engine, "A\nb\nc\n")
    engine.checkout("main")
    assert engine.merge("feature")["status"] == "fast-forward"
    assert engine.head() == feature
    commit(engine, "A\nb\nC\n")
    engine.checkout("feature")
    commit(engine, "AA\nb\nc\n")
    engine.checkout("main")
    result = engine.merge("feature")
    assert result["status"] == "merged"
    assert (tmp_path / "file").read_text() == "AA\nb\nC\n"
    assert len(engine.commit_object(engine.head())["parents"]) == 2
    graph = engine.graph()
    assert sum(e["source"] == engine.head() for e in graph["edges"]) == 2


@pytest.mark.parametrize("kind", ["modify", "add", "delete", "binary"])
def test_conflict_resolve_abort(tmp_path, kind):
    engine = Gitmini(Repository.init(tmp_path))
    commit(engine, "base\n", path="anchor")
    if kind != "add":
        commit(engine, "base\n")
    engine.create_branch("feature")
    if kind == "delete":
        engine.remove("file")
        engine.commit("delete")
    else:
        commit(engine, "ours\x00" if kind == "binary" else "ours\n")
    ours = engine.head()
    engine.checkout("feature")
    theirs = commit(engine, "theirs\x00" if kind == "binary" else "theirs\n")
    engine.checkout("main")
    assert engine.merge("feature")["conflicts"] == ["file"]
    engine.abort_merge()
    assert engine.head() == ours and not engine.status()["merging"]
    engine.merge("feature")
    engine.resolve_conflict("file", "theirs")
    merged = engine.commit("resolved")
    assert engine.commit_object(merged)["parents"] == [ours, theirs]
    assert engine.status()["staged"] == []
