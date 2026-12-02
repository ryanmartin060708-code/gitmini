"""Create a temporary real repository used only by browser integration tests."""
import tempfile
from pathlib import Path

import uvicorn
from gitmini.api.main import create_app
from gitmini.core.repository import Repository
from gitmini.core.service import Gitmini


with tempfile.TemporaryDirectory(prefix="gitmini-browser-") as directory:
    root = Path(directory) / "workspace"
    engine = Gitmini(Repository.init(root))
    (root / "readme.txt").write_text("A local-first workspace.\n")
    (root / "config.txt").write_text("theme=dark\n")
    engine.add(["."])
    engine.commit("Start the workspace", "Alex Morgan")
    engine.create_branch("feature/graph")
    (root / "readme.txt").write_text("A local-first workspace.\nDocument the workflow.\n")
    engine.add(["."])
    engine.commit("Document the local workflow", "Alex Morgan")
    engine.checkout("feature/graph")
    (root / "config.txt").write_text("theme=dark\ngraph=enabled\n")
    engine.add(["."])
    engine.commit("Add the graph configuration", "Jamie Chen")
    engine.checkout("main")
    engine.merge("feature/graph", "Alex Morgan")
    (root / "notes.txt").write_text("Review the new graph.\n")
    conflict_root = Path(directory) / "conflicts"
    conflict_engine = Gitmini(Repository.init(conflict_root))
    conflict_file = conflict_root / "shared.txt"
    conflict_file.write_text("base\n")
    conflict_engine.add(["."])
    conflict_engine.commit("Base")
    conflict_engine.create_branch("feature")
    conflict_file.write_text("main change\n")
    conflict_engine.add(["."])
    conflict_engine.commit("Main change")
    conflict_engine.checkout("feature")
    conflict_file.write_text("feature change\n")
    conflict_engine.add(["."])
    conflict_engine.commit("Feature change")
    conflict_engine.checkout("main")
    conflict_engine.merge("feature")
    uvicorn.run(create_app([root, Path(directory) / "empty", conflict_root]), host="127.0.0.1", port=8000)
