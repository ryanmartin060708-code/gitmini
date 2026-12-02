# Validation record

Validated on Windows with Python 3.12.8, Node.js 24.16.0 and installed Chrome.

| Check | Result |
|---|---|
| Backend Pytest suite | 29 passed |
| Installed `gitmini --help` | Passed; all commands registered |
| Python package compilation | Passed |
| Frontend TypeScript / production build | Passed |
| Frontend ESLint | Passed |
| Vitest graph-layout suite | 2 passed, including 600-commit history |
| Playwright against real temporary repositories | 3 passed |

The acceptance test verifies selective staging of three files, diverging branches, conflicting changes, API conflict resolution, a two-parent merge, actual graph edges, inspection of every commit and restoring an earlier snapshot. CLI/API tests verify shared state. Checkout tests inject metadata publication failure, simulate interruption and corrupt a target object to verify protection before changes.

Browser tests verify real React Flow nodes and edges, branch labels, parent links and changed-file panels, zoom/fit/filter controls, stage/commit, branch creation, file exploration, mobile overflow, loading/error/initialization/empty states and merge conflict resolution.

The backend run emits one dependency deprecation warning from Starlette's httpx test adapter; no tests fail. Browser runner environment notices are non-failing. The application has not been validated on Linux/macOS or network filesystems. See README limitations for deliberately scoped functionality.
