import json

from fastapi.testclient import TestClient

from gitmini.api.main import create_app
from gitmini.cli.main import main
from gitmini.core.repository import Repository
from gitmini.core.service import Gitmini


def test_cli_api_synchronization_and_security(tmp_path, capsys):
    app = create_app([tmp_path])
    client = TestClient(app, headers={"X-Gitmini-Client": "dashboard"})
    assert client.get("/api/status").status_code == 404
    assert main(["-C", str(tmp_path), "init"]) == 0
    (tmp_path / "file").write_text("hello")
    assert main(["-C", str(tmp_path), "add", "."]) == 0
    assert len(client.get("/api/status").json()["staged"]) == 1
    response = client.post("/api/commits", json={"message": "from API"})
    assert response.status_code == 201
    oid = response.json()["result"]
    assert Gitmini(Repository(tmp_path)).head() == oid
    assert client.get("/api/graph").json()["result"]["nodes"][0]["id"] == oid
    assert client.get("/api/file", params={"path": "../secret"}).status_code == 400
    assert client.post("/api/stage", json={"paths": [".gitmini/state.json"]}).status_code == 400
    assert client.get("/api/status", params={"repo": str(tmp_path.parent)}).status_code == 400
    assert client.post("/api/commits", json={"message": ""}).status_code == 422
    assert client.get("/api/status", headers={"Origin": "https://attacker.example"}).status_code == 403
    assert TestClient(app).post("/api/branches", json={"name": "bad"}).status_code == 403
    assert client.get("/api/status", headers={"Host": "attacker.example"}).status_code == 400
    assert main(["-C", str(tmp_path), "--json", "log"]) == 0
    assert "from API" in capsys.readouterr().out


def test_cli_subdirectory_and_errors(tmp_path, capsys):
    main(["-C", str(tmp_path), "init"])
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a").write_text("a")
    assert main(["-C", str(tmp_path / "sub"), "add", "."]) == 0
    assert main(["-C", str(tmp_path), "commit", "-m", "initial"]) == 0
    assert main(["-C", str(tmp_path), "commit", "-m", "empty"]) == 1
    assert "No staged changes" in capsys.readouterr().err
