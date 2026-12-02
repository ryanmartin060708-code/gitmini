from pathlib import PurePosixPath

from gitmini.storage.object_store import ObjectStore
from gitmini.utils.exceptions import InvalidObject

Snapshot = dict[str, dict[str, str]]


def build_tree(store: ObjectStore, files: Snapshot) -> str:
    """Build reusable nested trees from a complete flat index."""
    root: dict = {}
    for path, entry in sorted(files.items()):
        parts = PurePosixPath(path).parts
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = entry

    def write(node: dict) -> str:
        entries = []
        for name, value in sorted(node.items()):
            if "oid" in value and isinstance(value["oid"], str):
                store.read(value["oid"], "blob")
                entries.append({"name": name, "type": "blob", **value})
            else:
                entries.append({"name": name, "type": "tree", "mode": "040000", "oid": write(value)})
        return store.write_json("tree", entries)

    return write(root)


def flatten_tree(store: ObjectStore, oid: str) -> Snapshot:
    result: Snapshot = {}
    pending = [(oid, "")]
    while pending:
        tree_id, prefix = pending.pop()
        entries = store.read_json(tree_id, "tree")
        if not isinstance(entries, list):
            raise InvalidObject("Invalid tree entries")
        names = set()
        for entry in entries:
            if not isinstance(entry, dict) or not {"name", "type", "oid", "mode"} <= entry.keys():
                raise InvalidObject("Malformed tree entry")
            name = entry["name"]
            if not isinstance(name, str) or not name or "/" in name or "\\" in name or name in {".", ".."} or name.lower() in names:
                raise InvalidObject("Invalid or duplicate tree name")
            names.add(name.lower())
            path = prefix + name
            if entry["type"] == "tree":
                pending.append((entry["oid"], path + "/"))
            elif entry["type"] == "blob" and entry["mode"] in {"100644", "100755"}:
                result[path] = {"oid": entry["oid"], "mode": entry["mode"]}
            else:
                raise InvalidObject("Invalid tree type or mode")
    return result
