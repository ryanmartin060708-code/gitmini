import { useState } from "react";
import { useAction, useRepoQuery } from "../hooks/useRepository";
import type { Conflict, Status } from "../types";
import { ErrorMessage } from "./Common";

function ConflictEditor({ conflict }: { conflict: Conflict }) {
  const [content, setContent] = useState(conflict.ours.content ?? "");
  const action = useAction();
  const resolve = (choice: string) =>
    action.mutate({
      endpoint: "conflicts/resolve",
      body: { path: conflict.path, choice, content },
    });
  return (
    <div className="conflict">
      <h3>{conflict.path}</h3>
      <div className="conflict-sides">
        {(["ours", "theirs"] as const).map((side) => (
          <div key={side}>
            <div className="section-heading">
              <span>
                {side === "ours" ? "Current branch" : "Incoming branch"}
              </span>
              <button disabled={action.isPending} onClick={() => resolve(side)}>
                Use {side}
              </button>
            </div>
            <pre>
              {conflict[side].binary
                ? "Binary file"
                : (conflict[side].content ?? "(deleted)")}
            </pre>
          </div>
        ))}
      </div>
      <details>
        <summary>Edit a resolution</summary>
        <label>
          Resolved content
          <textarea
            rows={7}
            value={content}
            onChange={(e) => setContent(e.target.value)}
          />
        </label>
        <div className="button-row">
          <button disabled={action.isPending} onClick={() => resolve("manual")}>
            Stage resolution
          </button>
          <button disabled={action.isPending} onClick={() => resolve("delete")}>
            Resolve as deletion
          </button>
        </div>
      </details>
      <ErrorMessage error={action.error} />
    </div>
  );
}

export function MergePanel() {
  const conflicts = useRepoQuery<Conflict[]>("conflicts");
  const status = useRepoQuery<Status>("status");
  const action = useAction();
  return (
    <section className="merge-panel">
      <div className="section-heading">
        <div>
          <h2>Merge in progress</h2>
          <p>
            <code>{status.data?.merge_source}</code> into{" "}
            <code>{status.data?.branch ?? "detached HEAD"}</code>
          </p>
          <p>
            {conflicts.data?.length
              ? "Resolve each conflict, then commit the merge below."
              : "All conflicts resolved. Commit to finish the merge."}
          </p>
        </div>
        <button
          disabled={action.isPending}
          onClick={() => {
            if (
              confirm(
                "Abort this merge and restore the pre-merge files? Current tracked contents will be backed up in .gitmini.",
              )
            )
              action.mutate({ endpoint: "merge/abort", body: {} });
          }}
        >
          Abort merge
        </button>
      </div>
      <ErrorMessage error={conflicts.error ?? action.error} />
      {conflicts.data?.map((c) => (
        <ConflictEditor key={c.path} conflict={c} />
      ))}
    </section>
  );
}
