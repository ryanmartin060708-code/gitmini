# Architecture

CLI and FastAPI invoke the same framework-independent Python engine. React consumes the API.

Immutable objects use SHA-256 over `type + space + byte length + NUL + content`.
Mutable HEAD, branch references, the staging index and merge state live in one atomically replaced `.gitmini/state.json` document. This deliberately improves on separate ref/index files: a successful metadata update cannot leave the index and branch disagreeing. Working-tree updates are a separate operation and are not claimed to be crash-atomic.

All mutations take an exclusive repository lock shared between API and CLI.

The index is a complete proposed snapshot, as in Git. Committing resets staged *differences* by advancing HEAD; it does not empty the index. Trees are recursive and unchanged subtrees deduplicate automatically. Checkout preflights all blobs and destinations and rolls back ordinary filesystem write errors. Untracked collisions and file/directory transitions are rejected conservatively.

```mermaid
flowchart TD
  CLI[argparse CLI] --> Service[Gitmini service]
  React[React / TypeScript] --> API[FastAPI + Pydantic]
  API --> Service
  Service --> Core[Staging / commits / checkout / diff / merge / DAG]
  Core --> Worktree[Validated filesystem interaction]
  Core --> Storage[Objects + atomic JSON + exclusive lock]
  Storage --> Disk[(Local .gitmini directory)]
  Worktree --> Files[Working files]
```

## Module boundaries

- `core/repository.py`: initialization and discovery.
- `core/engine.py`: staging, status, commits and topological history.
- `core/tree.py`, `core/worktree.py`: nested trees, scanning and ignores.
- `core/checkout.py`: branches, checkout, restoration, journal rollback/recovery.
- `core/diff.py`: Myers edit scripts, unified patches and text-merge primitives.
- `core/merge.py`: common ancestors, merging, resolution and abort.
- `core/graph.py`: reachable DAG data; `core/service.py` composes the public engine.
- `storage/`: independent object/metadata persistence.
- `api/`, `cli/`: adapters, validation, presentation and error mapping.
- `frontend/src/services/graphLayout.ts`: topology and visual lane layout.

The engine imports neither FastAPI nor CLI code. No subprocess, Git command, GitPython or pygit2 performs version-control operations.

## Frontend

React Router provides Overview, Commit Graph, Changes, Repository Explorer, Branches and Settings. TanStack Query owns server state; mutations invalidate queries. Selection, filters and inputs are ephemeral UI state. React Flow owns viewport navigation and is lazy-loaded separately from the main dashboard.

Neutral dark surfaces, restrained green accents, visible keyboard focus and responsive layouts support a developer-oriented interface. Custom graph nodes expose branches, HEAD and merge indicators; detail panels expose parents and diffs. Production contains no fixture history.

## Validation

Pytest uses temporary repositories for storage, staging, branches, checkout, diff, merging, recovery, API security and the full acceptance workflow. Myers is tested against an independent dynamic-programming LCS oracle. Vitest exercises graph layout including 600 commits. Playwright starts the real API and temporary repositories to verify graph interaction, staging/commit, branching, exploration, conflict resolution, mobile width and empty/loading/error states.
