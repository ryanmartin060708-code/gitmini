# gitmini

A working Git-inspired version control system built from scratch in Python, with a CLI and React dashboard. Both interfaces share one engine and on-disk repository. **No Git commands or version-control libraries power gitmini operations.**

## Features

- SHA-256 blobs, recursive trees and commits with deduplication and integrity checks.
- Selective staging, deletion, unstaging, ignores, complete snapshots and working-tree status.
- Branch management, safe checkout, detached HEAD, restoration and topological history.
- Myers diff, binary detection, three-way merging, conflict resolution and merge abort.
- Repository locking, atomic metadata, checkout rollback and interruption recovery.
- FastAPI with validated paths, repository allowlists and local browser protections.
- React dashboard with real statistics, staging, commits, branches, file exploration and merge resolution.
- Interactive React Flow DAG with branch lanes, HEAD/merge indicators, pan/zoom, filtering, parent navigation and commit diffs.

## Installation

Requires Python **3.11+**, Node.js **22.12+**, npm, and a local filesystem with hard-link support. Git itself is not required to operate repositories.

From the project root in Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".\backend[test]"
.\.venv\Scripts\Activate.ps1
gitmini --help
cd frontend
npm ci
```

On macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e './backend[test]'
cd frontend && npm ci
```

The environment in this workspace is already installed. Without activation, use `.venv/Scripts/gitmini.exe` on Windows or `.venv/bin/gitmini` on Unix. uv is also supported: `uv venv --python 3.12 .venv`, then `uv pip install --python .venv/Scripts/python.exe -e "./backend[test]"` on Windows.

## Run backend and frontend

In a terminal with the Python environment activated:

```powershell
gitmini serve --repo "C:\path\to\your\project"
```

The API listens on **http://127.0.0.1:8000**. The directory can already contain files; initialize it from the dashboard or CLI. Repeat `--repo` to allow several repositories. The browser cannot register arbitrary filesystem paths.

In another terminal:

```powershell
cd frontend
npm run dev
```

Open **http://127.0.0.1:5173**. Vite proxies `/api` to Python. Interactive API documentation is at **http://127.0.0.1:8000/docs**. Port 5173 is fixed to match origin protections.

The dashboard shows real data or an initialization/empty state. No demonstration history is injected. CLI and dashboard share `.gitmini` files; queries refresh after actions and poll every four seconds.

## CLI walkthrough

Inside a separate project you want to version:

```bash
gitmini init
gitmini add .
gitmini status
gitmini commit -m "Initial snapshot" --author "Your Name"
gitmini branch feature/work
gitmini checkout feature/work
# Edit files in your editor.
gitmini add path/to/file
gitmini diff --staged
gitmini commit -m "Implement the idea"
gitmini checkout main
gitmini merge feature/work
gitmini log
gitmini show HEAD
gitmini graph
```

Use `gitmini -C path/to/project status` from another directory, or `gitmini --json status` for structured output. `gitmini init --default-branch trunk` configures the initial branch. `GITMINI_AUTHOR` sets the default CLI author.

```bash
gitmini diff                         # working tree vs index
gitmini diff --staged                # index vs HEAD
gitmini diff FULL_ID_1 FULL_ID_2      # compare snapshots
gitmini unstage path/to/file         # reset index entry to HEAD
gitmini restore path/to/file         # discard unstaged edits using index
gitmini rm path/to/file              # remove clean tracked file and stage deletion
gitmini checkout FULL_COMMIT_ID      # detached HEAD; dirty changes are protected
gitmini branch -d feature/work       # only merged, non-current branches
```

For conflicts, inspect `gitmini status`, edit markers, stage resolved files with `gitmini add`, then commit. Both parents are retained. The dashboard also offers side-by-side views, choose-side, manual-text and deletion resolutions. `gitmini merge --abort` restores the pre-merge snapshot and backs up current tracked content in `.gitmini/merge-abort-backup.json`.

## Ignore rules

Create `.gitminiignore` with case-sensitive globs or directory prefixes:

```text
# Generated files
node_modules/
.venv/
dist/
*.log
```

Patterns match relative paths, path components or directory prefixes. Blank lines and comments are ignored. Negation and Git's full ignore syntax are unsupported. Tracked files remain tracked regardless of ignore rules. `.gitmini` and `.git` directories are always excluded. Symlinks/junctions are never followed for staging or checkout.

## Architecture

```mermaid
flowchart LR
  CLI[CLI] --> Engine[Python engine]
  UI[React dashboard] --> API[FastAPI]
  API --> Engine
  Engine --> Objects[Immutable SHA-256 objects]
  Engine --> State[Atomic state + locking]
  Engine --> Files[Validated working tree]
```

The framework-independent core owns all version-control behavior. The index is a complete proposed snapshot. Empty ordinary commits are rejected; completed merges can create two-parent commits with unchanged trees. HEAD, branches, index and merge state share one atomically replaced JSON document to prevent split updates. Checkout/merge additionally journal original file contents.

See [architecture](docs/architecture.md), [object storage and recovery](docs/object-storage.md), [algorithms](docs/algorithms.md), and [API reference](docs/api-reference.md).

## Screenshots

Captured by Playwright from a real temporary repository created through the engine. This fixture is not loaded by the application.

![gitmini commit graph](docs/screenshots/commit-graph.png)

## Tests

With the environment activated:

```powershell
python -m pytest backend/tests -q
gitmini --help
cd frontend
npm run typecheck
npm run lint
npm test
npm run build
npm run test:e2e
```

Browser tests use installed Chrome and start the real API and Vite on ports 8000 and 5173. Stop other servers on those ports first. Tests use temporary repositories, never the source workspace. The Playwright server command targets Windows; on Unix change it to `../.venv/bin/python ../scripts/e2e_server.py`. For Playwright Chromium, remove `channel: 'chrome'` and run `npx playwright install chromium`.

Backend acceptance tests cover three files, selective staging, divergent branches, conflicts, API resolution, two-parent commits, graph inspection, historical checkout and CLI/API synchronization. Other tests cover corruption, locking, traversal and recovery. Frontend tests check 600-commit layout and browser workflows including conflict resolution.

## Safety and recovery

Checkout refuses staged/unstaged changes and untracked collisions. Branch deletion refuses unmerged history. Restore intentionally discards that file's unstaged edits. Merge abort restores the original snapshot after backing up current tracked contents.

After a crash, confirm the PID in `.gitmini/LOCK` has exited before removing a stale lock. If `transaction.json` remains, run `gitmini recover` before editing affected files. This explicitly rolls back the interrupted operation. See the storage document for backup access. The project does not claim power-loss-proof transactions.

This is a **local, single-user developer tool**. Do not expose it remotely without authentication, authorization and TLS. Origin/header guards protect against browser requests, not other programs on the same computer.

## Known limitations and future work

- No remotes, push/pull, Git-format interoperability, rebase, stash, rename detection, hooks or garbage collection.
- Full commit hashes required; abbreviated hash resolution is not implemented.
- File/directory transitions and structural merge conflicts require manual cleanup/renaming. Multiple best merge bases are rejected.
- Binary conflicts require explicit selection or external editing. Symlinks, submodules, ACLs and empty directories are not versioned. Executable mode is preserved on Unix, normalized on Windows.
- Unified diffs use full-file hunks. Comparison caps: 500 KB, 6000 combined lines and 1024 edits; file previews: 1 MB. Large concurrent changes require manual resolution.
- The graph fetches all reachable commits; layout is tested at 600 commits, with no pagination or global edge-crossing minimization.
- Working-tree changes are journaled, not fully atomic filesystem transactions. Reads during writes can briefly observe intermediate state. Network filesystems and hostile concurrent filesystem edits are outside the supported model.
- Future improvements: graph pagination, compact diff hunks, rename-aware merges, stronger filesystem transactions, a packaged launcher and authenticated remote collaboration.
