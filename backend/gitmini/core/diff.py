from typing import Sequence


class DiffLimit(Exception):
    """A text comparison exceeds the bounded interactive edit budget."""


def myers(a: Sequence[str], b: Sequence[str]) -> list[tuple[str, str]]:
    """Shortest insertion/deletion edit script using Myers' frontier search."""
    frontier = {1: 0}
    trace = []
    n, m = len(a), len(b)
    for depth in range(n + m + 1):
        if depth > 1024:
            raise DiffLimit("Text differs by more than 1024 insertions/deletions")
        trace.append(frontier.copy())
        for diagonal in range(-depth, depth + 1, 2):
            if diagonal == -depth or (diagonal != depth and frontier.get(diagonal - 1, -1) < frontier.get(diagonal + 1, -1)):
                x = frontier.get(diagonal + 1, 0)
            else:
                x = frontier.get(diagonal - 1, 0) + 1
            y = x - diagonal
            while x < n and y < m and a[x] == b[y]:
                x, y = x + 1, y + 1
            frontier[diagonal] = x
            if x >= n and y >= m:
                operations = []
                for d in range(depth, -1, -1):
                    previous = trace[d]
                    k = x - y
                    if k == -d or (k != d and previous.get(k - 1, -1) < previous.get(k + 1, -1)):
                        previous_k = k + 1
                    else:
                        previous_k = k - 1
                    previous_x = previous.get(previous_k, 0)
                    previous_y = previous_x - previous_k
                    while x > previous_x and y > previous_y:
                        x, y = x - 1, y - 1
                        operations.append((" ", a[x]))
                    if d:
                        if x == previous_x:
                            y -= 1
                            operations.append(("+", b[y]))
                        else:
                            x -= 1
                            operations.append(("-", a[x]))
                return list(reversed(operations))
    return []


def text_content(data: bytes) -> str | None:
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def file_diff(path: str, before: bytes | None, after: bytes | None) -> dict:
    old, new = text_content(before or b""), text_content(after or b"")
    result = {"path": path, "status": "added" if before is None else "deleted" if after is None else "modified",
              "binary": old is None or new is None, "additions": 0, "deletions": 0, "patch": ""}
    if result["binary"]:
        result["patch"] = f"Binary files differ: {path}"
        return result
    # Avoid quadratic-memory frontier traces for very large files.
    if len(old) + len(new) > 500_000 or len(old.splitlines()) + len(new.splitlines()) > 6000:
        result["patch"] = "Text diff exceeds the interactive limit (500 KB / 6000 lines)."
        return result
    a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
    try:
        operations = myers(a, b)
    except DiffLimit:
        result["patch"] = "Text diff exceeds the interactive edit limit (1024 edits)."
        return result
    result["additions"] = sum(op == "+" for op, _ in operations)
    result["deletions"] = sum(op == "-" for op, _ in operations)
    lines = [f"--- {'a/' + path if before is not None else '/dev/null'}\n",
             f"+++ {'b/' + path if after is not None else '/dev/null'}\n",
             f"@@ -{1 if a else 0},{len(a)} +{1 if b else 0},{len(b)} @@\n"]
    for op, line in operations:
        lines.append(op + line)
        if not line.endswith("\n"):
            lines.append("\n\\ No newline at end of file\n")
    result["patch"] = "".join(lines)
    return result


def edits(base: list[str], variant: list[str]) -> list[tuple[int, int, list[str]]]:
    result = []
    position = 0
    start = None
    replacement = []
    for op, line in myers(base, variant) + [(" ", "")]:
        if op == " ":
            if start is not None:
                result.append((start, position, replacement))
                start, replacement = None, []
            position += 1
        else:
            if start is None:
                start = position
            if op == "-":
                position += 1
            else:
                replacement.append(line)
    return result


def merge_text(base: bytes, ours: bytes, theirs: bytes) -> bytes | None:
    decoded = [text_content(data) for data in (base, ours, theirs)]
    if any(value is None for value in decoded):
        return None
    if sum(len(value) for value in decoded) > 500_000 or sum(len(value.splitlines()) for value in decoded) > 6000:
        return None
    ancestor, left, right = [value.splitlines(keepends=True) for value in decoded]
    try:
        left_edits, right_edits = edits(ancestor, left), edits(ancestor, right)
    except DiffLimit:
        return None
    combined = list(left_edits)
    for incoming in right_edits:
        if incoming in combined:
            continue
        s, e, _ = incoming
        for a, b, _ in left_edits:
            if max(s, a) < min(e, b) or (s == e and a <= s <= b) or (a == b and s <= a <= e):
                return None
        combined.append(incoming)
    result = ancestor[:]
    for start, end, replacement in sorted(combined, key=lambda item: (item[0], item[1]), reverse=True):
        result[start:end] = replacement
    return "".join(result).encode("utf-8")


class DiffOperations:
    def diff(self, before: str | None = None, after: str | None = None, staged: bool = False, path: str | None = None) -> list[dict]:
        state = self.state()
        if before and after:
            old, new = self.snapshot(self.resolve(before)), self.snapshot(self.resolve(after))
        elif before or after:
            raise ValueError("Specify both commit references")
        elif staged:
            old, new = self.snapshot(self.head(state)), state["index"]
        else:
            old = state["index"]
            new = {p: self.worktree.entry(p) for p in self.worktree.files(old) if p in old}
        result = []
        for change in self.changes(old, new):
            p = change["path"]
            if path and p != path:
                continue
            a = self.store.read(old[p]["oid"], "blob") if p in old else None
            b = (self.repo.root / p).read_bytes() if not before and not staged and p in new else self.store.read(new[p]["oid"], "blob") if p in new else None
            result.append(file_diff(p, a, b))
        return result

    def show(self, reference: str) -> dict:
        oid = self.resolve(reference)
        commit = self.commit_object(oid)
        old = self.snapshot(commit["parents"][0] if commit["parents"] else None)
        new = self.snapshot(oid)
        changes = [file_diff(c["path"], self.store.read(old[c["path"]]["oid"], "blob") if c["path"] in old else None,
                            self.store.read(new[c["path"]]["oid"], "blob") if c["path"] in new else None)
                   for c in self.changes(old, new)]
        return {"id": oid, **commit, "changes": changes}
