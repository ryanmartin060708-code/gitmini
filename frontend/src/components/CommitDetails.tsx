import { X, ArrowUpRight } from "lucide-react";
import { useAction, useRepoQuery } from "../hooks/useRepository";
import type { Detail } from "../types";
import { ErrorMessage, Loading, PatchViewer } from "./Common";

export function CommitDetails({
  id,
  select,
  close,
}: {
  id: string;
  select: (id: string) => void;
  close: () => void;
}) {
  const query = useRepoQuery<Detail>(`commits/${id}`);
  const action = useAction();
  return (
    <aside className="detail-panel" aria-label="Commit details">
      <div className="panel-heading">
        <h2>Commit details</h2>
        <button
          className="icon-button"
          onClick={close}
          aria-label="Close details"
        >
          <X size={18} />
        </button>
      </div>
      {query.isPending && <Loading />}
      <ErrorMessage error={query.error} />
      {query.data && (
        <>
          <h3>{query.data.message}</h3>
          <code className="full-hash">{id}</code>
          <dl>
            <dt>Author</dt>
            <dd>{query.data.author}</dd>
            <dt>Committed</dt>
            <dd>{new Date(query.data.timestamp).toLocaleString()}</dd>
            <dt>Parents</dt>
            <dd>
              {query.data.parents.length
                ? query.data.parents.map((parent) => (
                    <button
                      className="text-button"
                      key={parent}
                      onClick={() => select(parent)}
                    >
                      {parent.slice(0, 8)} <ArrowUpRight size={12} />
                    </button>
                  ))
                : "Initial commit"}
            </dd>
          </dl>
          <button
            disabled={action.isPending}
            onClick={() =>
              action.mutate({ endpoint: "checkout", body: { name: id } })
            }
          >
            Checkout snapshot
          </button>
          <p className="hint">
            Opens a detached HEAD. Local changes must be clean.
          </p>
          <ErrorMessage error={action.error} />
          <div className="section-heading">
            <h3>Changed files</h3>
            <span>{query.data.changes.length}</span>
          </div>
          {query.data.changes.map((patch) => (
            <PatchViewer key={patch.path} patch={patch} />
          ))}
        </>
      )}
    </aside>
  );
}
