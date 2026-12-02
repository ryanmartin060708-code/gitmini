import os
from pathlib import Path

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from gitmini.api.schemas import CommitRequest, InitRequest, Named, PathRequest, Paths, RepositoryInfo, Resolution, Result, Status
from gitmini.core.repository import Repository
from gitmini.core.service import Gitmini
from gitmini.core.diff import text_content
from gitmini.utils.exceptions import GitminiError, RepositoryNotFound, ObjectNotFound, InvalidPath, RepositoryBusy, DirtyWorkingDirectory, MergeConflict
from gitmini.utils.paths import safe_path


def create_app(repositories: list[Path] | None = None) -> FastAPI:
    """Expose only paths explicitly allowlisted by the local server operator."""
    configured = repositories if repositories is not None else [Path(p) for p in os.environ.get("GITMINI_REPOS", ".").split(os.pathsep)]
    allowed = {str(i): Path(path).resolve() for i, path in enumerate(configured)}
    app = FastAPI(title="gitmini API", version="0.1.0")
    origins = {"http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8000", "http://127.0.0.1:8000"}
    app.add_middleware(CORSMiddleware, allow_origins=sorted(origins), allow_methods=["GET", "POST", "DELETE"], allow_headers=["Content-Type", "X-Gitmini-Client"])
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])

    @app.middleware("http")
    async def local_guard(request: Request, call_next):
        origin = request.headers.get("origin")
        if origin and origin not in origins:
            return JSONResponse(status_code=403, content={"error": {"code": "ForbiddenOrigin", "message": "Only the local dashboard may access this API"}})
        if request.method in {"POST", "DELETE", "PUT", "PATCH"} and request.headers.get("x-gitmini-client") != "dashboard":
            return JSONResponse(status_code=403, content={"error": {"code": "ClientRequired", "message": "X-Gitmini-Client: dashboard is required"}})
        return await call_next(request)

    @app.exception_handler(GitminiError)
    async def domain_error(request, exc):
        status = 404 if isinstance(exc, (RepositoryNotFound, ObjectNotFound)) else 409 if isinstance(exc, (RepositoryBusy, DirtyWorkingDirectory, MergeConflict)) else 400
        return JSONResponse(status_code=status, content={"error": {"code": type(exc).__name__, "message": str(exc)}})

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        return JSONResponse(status_code=422, content={"error": {"code": "InvalidInput", "message": "; ".join(e["msg"] for e in exc.errors())}})

    @app.exception_handler(OSError)
    async def filesystem_error(request, exc):
        return JSONResponse(status_code=500, content={"error": {"code": "FilesystemError", "message": "Filesystem operation failed; check permissions and disk space"}})

    def root(repo: str = Query(default="0")) -> Path:
        if repo not in allowed:
            raise InvalidPath("Repository is not in the server allowlist")
        return allowed[repo]

    def engine(path: Path = Depends(root)) -> Gitmini:
        return Gitmini(Repository(path))

    @app.get("/api/repositories", response_model=list[RepositoryInfo])
    def repositories_list():
        return [{"id": key, "name": path.name, "path": str(path), "initialized": (path / ".gitmini").is_dir()} for key, path in allowed.items()]

    @app.post("/api/init", response_model=Result, status_code=201)
    def initialize(body: InitRequest, path: Path = Depends(root)):
        return {"result": str(Repository.init(path, body.default_branch).root)}

    @app.get("/api/status", response_model=Status)
    def status(service: Gitmini = Depends(engine)):
        return service.status()

    @app.get("/api/info", response_model=Result)
    def info(service: Gitmini = Depends(engine)):
        return {"result": {"name": service.repo.root.name, "path": str(service.repo.root), "config": service.repo.config,
                "branch_count": len(service.branches()), "commit_count": len(service.graph()["nodes"]), "status": service.status()}}

    @app.get("/api/files", response_model=Result)
    def files(service: Gitmini = Depends(engine)):
        return {"result": sorted(service.state()["index"])}

    @app.get("/api/file", response_model=Result)
    def file(path: str, service: Gitmini = Depends(engine)):
        target = safe_path(service.repo.root, path)
        if path not in service.state()["index"]:
            raise InvalidPath("Only tracked files may be inspected")
        if not target.is_file():
            raise InvalidPath("Tracked file is absent from the working tree")
        if target.stat().st_size > 1_000_000:
            return {"result": {"content": None, "binary": False, "too_large": True}}
        content = text_content(target.read_bytes())
        return {"result": {"content": content, "binary": content is None, "too_large": False}}

    @app.post("/api/stage", response_model=Status)
    def stage(body: Paths, service: Gitmini = Depends(engine)):
        return service.add(body.paths)

    @app.post("/api/unstage", response_model=Status)
    def unstage(body: Paths, service: Gitmini = Depends(engine)):
        return service.unstage(body.paths)

    @app.post("/api/restore", response_model=Status)
    def restore(body: PathRequest, service: Gitmini = Depends(engine)):
        return service.restore(body.path)

    @app.post("/api/remove", response_model=Status)
    def remove(body: PathRequest, service: Gitmini = Depends(engine)):
        return service.remove(body.path)

    @app.get("/api/commits", response_model=Result)
    def commits(service: Gitmini = Depends(engine)):
        return {"result": service.history()}

    @app.get("/api/commits/{oid}", response_model=Result)
    def commit_detail(oid: str, service: Gitmini = Depends(engine)):
        return {"result": service.show(oid)}

    @app.post("/api/commits", response_model=Result, status_code=201)
    def commit(body: CommitRequest, service: Gitmini = Depends(engine)):
        return {"result": service.commit(body.message, body.author)}

    @app.get("/api/branches", response_model=Result)
    def branches(service: Gitmini = Depends(engine)):
        return {"result": service.branches()}

    @app.post("/api/branches", response_model=Result, status_code=201)
    def create_branch(body: Named, service: Gitmini = Depends(engine)):
        return {"result": service.create_branch(body.name)}

    @app.delete("/api/branches", response_model=Result)
    def delete_branch(name: str, service: Gitmini = Depends(engine)):
        return {"result": service.delete_branch(name)}

    @app.post("/api/checkout", response_model=Status)
    def checkout(body: Named, service: Gitmini = Depends(engine)):
        return service.checkout(body.name)

    @app.get("/api/diff", response_model=Result)
    def diff(before: str | None = None, after: str | None = None, staged: bool = False, path: str | None = None, service: Gitmini = Depends(engine)):
        if bool(before) != bool(after):
            raise InvalidPath("Specify both commit references")
        if path:
            safe_path(service.repo.root, path)
        return {"result": service.diff(before, after, staged, path)}

    @app.get("/api/graph", response_model=Result)
    def graph(branch: str | None = None, service: Gitmini = Depends(engine)):
        return {"result": service.graph(branch)}

    @app.post("/api/merge", response_model=Result)
    def merge(body: Named, service: Gitmini = Depends(engine)):
        return {"result": service.merge(body.name)}

    @app.get("/api/conflicts", response_model=Result)
    def conflicts(service: Gitmini = Depends(engine)):
        return {"result": service.conflicts()}

    @app.post("/api/conflicts/resolve", response_model=Status)
    def resolve(body: Resolution, service: Gitmini = Depends(engine)):
        return service.resolve_conflict(body.path, body.choice, body.content)

    @app.post("/api/merge/abort", response_model=Status)
    def abort(service: Gitmini = Depends(engine)):
        return service.abort_merge()

    return app


app = create_app()
