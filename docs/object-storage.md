# Object storage and recovery

gitmini stores independent repositories in `.gitmini/`. It does not read or write Git's `.git` format.

```text
.gitmini/
  objects/ab/cdef...           # immutable SHA-256 objects
  config.json                 # format version and default branch
  state.json                  # HEAD, branches, complete index, merge state
  LOCK                        # only while a mutation runs
  transaction.json            # during checkout/merge working-tree writes
  merge-abort-backup.json      # optional backup from the last aborted merge
```

## Serialization and integrity

Objects contain `type + space + decimal payload byte length + NUL + payload`. SHA-256 of these bytes is the object ID: 64 lowercase hexadecimal characters. The first two select a directory; the remaining 62 form its filename.

- **Blob:** raw file bytes, including binary data.
- **Tree:** canonical JSON array sorted by filename. Entries have `name`, `type`, `oid` and `mode`. Directories point to nested trees; files to blobs. Modes are `040000`, `100644` or `100755`.
- **Commit:** canonical JSON containing `tree`, `parents`, `message`, `author` and an ISO 8601 UTC `timestamp`. Ordinary commits have zero or one parent; merges have two.

Canonical JSON uses UTF-8, sorted keys, no insignificant whitespace and unescaped Unicode. Identical content and type produce identical IDs. Timestamps are part of commit content.

Creation flushes a temporary sibling, then publishes it with an exclusive hard link. Existing objects are verified, never overwritten. Reads verify the hash, type and payload size. Unchanged blobs and nested trees deduplicate automatically. The filesystem must support hard links, such as NTFS and ordinary Linux/macOS filesystems.

Metadata is flushed to a temporary sibling and atomically replaced. HEAD, branches, index and merge state share one document so they publish together. This deliberately replaces separate `HEAD`, `refs/heads/*` and `index.json` files.

## Staging and references

The index maps repository-relative POSIX paths to `{oid, mode}` and represents a complete proposed snapshot. Status compares HEAD to index for staged changes, then index to working files for unstaged changes. Committing preserves the index; its differences from the new HEAD become empty.

HEAD either names a branch or holds a detached commit ID. Branches are references, never repository copies. Deletion refuses the current branch and branch heads not reachable from the current HEAD.

## Locking and recovery

Mutations exclusively create `.gitmini/LOCK` containing their PID. Concurrent writers receive an error. After a crash, inspect that PID and remove a stale lock only after confirming the owning process has exited.

Checkout and merge validate objects and destinations, store original file bytes as blobs, and write a transaction journal before changing files. Ordinary exceptions roll back the journal. Interrupted processes leave it behind; new mutations are blocked until `gitmini recover` restores original files and state. Run recovery before editing affected paths. Empty directories created by an interrupted operation may remain.

This is not a fully crash-proof filesystem transaction. Directory entries are not fsynced portably, storage failure during rollback can require manual recovery, and readers may observe working-tree operations in flight.

Aborting a merge preserves current tracked bytes in immutable objects indexed by `.gitmini/merge-abort-backup.json`. To retrieve a backup, read its `oid` with `Repository(path).objects.read(oid, 'blob')` and write the bytes to a chosen file. The next abort replaces that backup index. No garbage collection removes the blobs.
