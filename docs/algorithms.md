# Algorithms

## Diff
The engine implements Myers' shortest insertion/deletion edit script. Each frontier tracks the farthest reachable x-coordinate per diagonal; backtracking retained frontiers reconstructs the edit script. Tests independently compare edit distance against a dynamic-programming LCS oracle. Unified output currently uses one full-file hunk, including missing-newline markers. Binary/non-UTF-8 files are identified without rendering their contents. Interactive text diffs are capped at 500 KB or 6000 combined lines to bound memory.

## Merge
Commit traversal is iterative and topological. The merge base is the common ancestor that is not an ancestor of another common candidate. Multiple best bases are rejected (recursive criss-cross merges are outside this version's scope). Fast-forwards move the branch and working snapshot. Three-way merge compares complete snapshots, then combines non-overlapping Myers edit ranges for changed text files. Conflicting insertions at edit boundaries are handled conservatively. Add/add, delete/modify, overlapping text and binary changes require explicit resolution. A completed merge references both heads.

Abort restores the pre-merge snapshot, preserving current tracked contents as immutable blobs indexed by `.gitmini/merge-abort-backup.json`. File/directory conflicts are rejected before changing the working tree.

Myers frontier depth is additionally capped at 1024 edits. Larger comparisons display an explicit limit message; concurrent file changes above the limit become conflicts rather than silently merging.

## Graph layout

The frontend reconstructs children from parent IDs and applies Kahn's child-first traversal, breaking ties by timestamp and hash. Generations are longest child-to-parent distances from visible tips. First parents inherit preferred child lanes; additional parents reserve new lanes. Occupancy checks prevent shared node positions. Coordinates derive from generation/lane spacing rather than input order or fixture coordinates. Both merge parents receive edges.

Missing parents are omitted from edges and visibly counted; disconnected components get separate lanes. Cyclic input is bounded rather than looping. React Flow node virtualization, pan/zoom and a minimap support long histories. Layout is tested at 600 commits, but fetches all reachable history without pagination and does not globally minimize edge crossings.

The UI follows [React Flow custom-node documentation](https://reactflow.dev/learn/customization/custom-nodes) and [TanStack Query invalidation](https://tanstack.com/query/latest/docs/framework/react/guides/query-invalidation).
