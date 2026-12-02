# Local API reference

Start `gitmini serve --repo /explicit/path`. The API binds to `127.0.0.1:8000`; interactive OpenAPI documentation is at `http://127.0.0.1:8000/docs`.

Repository IDs are numeric strings corresponding to the order of the server's `--repo` allowlist. Repository endpoints accept `?repo=0`. Requests cannot register arbitrary filesystem paths. Repeat `--repo` for multiple repositories, including paths not yet initialized.

Mutations require `X-Gitmini-Client: dashboard` and JSON bodies use `Content-Type: application/json`. Unknown origins are rejected. Dashboard origins are localhost/127.0.0.1 on port 5173. Host validation mitigates DNS rebinding. These are browser protections, not remote authentication: keep the server on loopback.

| Method | Path | Input / output |
|---|---|---|
| GET | `/api/repositories` | Allowlisted ID, name, path, initialized flag |
| POST | `/api/init` | `{default_branch?: "main"}` |
| GET | `/api/info` | Name, path, configuration, actual counts, status |
| GET | `/api/status` | Branch, HEAD, staged/unstaged/untracked, conflicts, merge state |
| GET | `/api/files` | Tracked paths in the index |
| GET | `/api/file?path=...` | UTF-8 working preview, binary flag, 1 MB cap |
| POST | `/api/stage` | `{paths: ["file", "directory", "."]}` |
| POST | `/api/unstage` | `{paths: ["file"]}` |
| POST | `/api/remove` | `{path: "file"}`; rejects local edits |
| POST | `/api/restore` | `{path: "file"}`; explicitly discards unstaged edits |
| GET | `/api/commits` | Current HEAD's history in child-first topology |
| GET | `/api/commits/{full-id}` | Metadata, changed files, line counts, patches |
| POST | `/api/commits` | `{message, author?: "Local user"}`; commit ID |
| GET | `/api/branches` | Name, commit ID, current flag |
| POST | `/api/branches` | `{name: "feature/name"}` |
| DELETE | `/api/branches?name=...` | Delete merged non-current branch |
| POST | `/api/checkout` | `{name: "branch-or-full-commit-id"}` |
| GET | `/api/diff` | `staged=true`, `path=...`, or `before=...&after=...` |
| POST | `/api/merge` | `{name: "source-branch"}`; merge status, conflicts |
| GET | `/api/conflicts` | Base/ours/theirs text, binary and existence flags |
| POST | `/api/conflicts/resolve` | `{path, choice: "ours"\|"theirs"\|"manual"\|"delete", content?: "..."}` |
| POST | `/api/merge/abort` | Restore pre-merge snapshot, back up tracked content |
| GET | `/api/graph` | Real nodes and child-to-parent edges; optional `branch=...` |

Status and repository-list responses are direct. Other success responses use `{ "result": ... }`. Domain errors use `{ "error": { "code": "ErrorName", "message": "Explanation" } }`. Validation failures return 422; missing repositories/objects 404; unsafe input 400; origin/client rejection 403; dirty-state/conflict/locking errors 409; filesystem failures 500. Create endpoints return 201.

Graph nodes include `id`, `short_id`, `message`, `author`, `timestamp`, `tree`, `parents`, `branches`, `is_head` and `is_merge`. Edges contain `{source: childId, target: parentId}`. Traversal includes all branch heads and detached HEAD with their reachable ancestors; no history is fabricated.

The dashboard invalidates queries after mutations and polls every four seconds for CLI updates. A reader during a CLI write can briefly observe intermediate working-tree files; refresh after completion.
