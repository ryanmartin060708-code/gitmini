import { useState } from "react";
import { Check, Plus, Minus, Undo2 } from "lucide-react";
import { useAction, useRepoQuery } from "../hooks/useRepository";
import type { Change, Patch, Status } from "../types";
import {
  Empty,
  ErrorMessage,
  Loading,
  PatchViewer,
} from "../components/Common";
import { MergePanel } from "../components/MergePanel";

export function Changes() {
  const status = useRepoQuery<Status>("status");
  const [selection, setSelection] = useState<{
    path: string;
    staged: boolean;
  } | null>(null);
  const diff = useRepoQuery<Patch[]>(
    `diff?staged=${selection?.staged ?? false}&path=${encodeURIComponent(selection?.path ?? "")}`,
    !!selection,
  );
  const [message, setMessage] = useState("");
  const action = useAction();
  if (status.isPending) return <Loading />;
  if (status.error) return <ErrorMessage error={status.error} />;
  const data = status.data!;
  const group = (title: string, files: Change[], staged: boolean) => (
    <section className="file-group">
      <div className="section-heading">
        <h3>{title}</h3>
        <span>{files.length}</span>
      </div>
      {files.map((file) => (
        <div
          className={`file-row ${selection?.path === file.path && selection.staged === staged ? "active" : ""}`}
          key={file.path}
        >
          <button
            className="file-select"
            onClick={() => setSelection({ path: file.path, staged })}
          >
            <span className={`file-status ${file.status}`}>
              {file.status[0].toUpperCase()}
            </span>
            <span>{file.path}</span>
          </button>
          <button
            className="icon-button"
            disabled={action.isPending}
            aria-label={`${staged ? "Unstage" : "Stage"} ${file.path}`}
            onClick={() =>
              action.mutate({
                endpoint: staged ? "unstage" : "stage",
                body: { paths: [file.path] },
              })
            }
          >
            {staged ? <Minus size={15} /> : <Plus size={15} />}
          </button>
          {!staged && file.status !== "added" && (
            <button
              className="icon-button"
              aria-label={`Restore ${file.path}`}
              disabled={action.isPending}
              onClick={() => {
                if (confirm(`Discard unstaged edits to ${file.path}?`))
                  action.mutate({
                    endpoint: "restore",
                    body: { path: file.path },
                  });
              }}
            >
              <Undo2 size={14} />
            </button>
          )}
        </div>
      ))}
    </section>
  );
  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <h1>Changes</h1>
          <p>Choose what belongs in your next commit.</p>
        </div>
        <button
          disabled={
            action.isPending ||
            (!data.unstaged.length && !data.untracked.length)
          }
          onClick={() =>
            action.mutate({ endpoint: "stage", body: { paths: ["."] } })
          }
        >
          <Plus size={16} />
          Stage all
        </button>
      </div>
      <ErrorMessage error={action.error} />
      {data.merging && <MergePanel />}
      <div className="changes-layout">
        <div className="changes-sidebar">
          {group("Staged changes", data.staged, true)}
          {group("Working changes", data.unstaged, false)}
          {group(
            "Untracked files",
            data.untracked.map((path) => ({ path, status: "added" })),
            false,
          )}
          <form
            className="commit-form"
            onSubmit={(e) => {
              e.preventDefault();
              action.mutate(
                { endpoint: "commits", body: { message } },
                { onSuccess: () => setMessage("") },
              );
            }}
          >
            <label htmlFor="commit-message">Commit message</label>
            <textarea
              id="commit-message"
              placeholder="Describe this change…"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              rows={4}
            />
            <button
              className="primary"
              disabled={
                action.isPending ||
                !message.trim() ||
                (!data.staged.length && !data.merging) ||
                !!data.conflicts.length
              }
            >
              <Check size={16} />{" "}
              {data.merging ? "Complete merge" : "Commit changes"}
            </button>
          </form>
        </div>
        <div className="diff-area">
          {selection ? (
            <>
              <ErrorMessage error={diff.error} />
              {diff.isPending ? (
                <Loading />
              ) : diff.data?.length ? (
                diff.data.map((patch) => (
                  <PatchViewer patch={patch} key={patch.path} />
                ))
              ) : (
                <Empty title="No tracked diff">
                  Untracked files appear in the diff after staging.
                </Empty>
              )}
            </>
          ) : (
            <Empty title="Select a file to inspect">
              Review a change, then stage it when it is ready.
            </Empty>
          )}
        </div>
      </div>
    </div>
  );
}
