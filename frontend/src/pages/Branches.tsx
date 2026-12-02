import { useState } from "react";
import { GitBranch, GitMerge, Trash2 } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useAction, useRepoQuery } from "../hooks/useRepository";
import type { Branch } from "../types";
import { ErrorMessage, Loading } from "../components/Common";

export function Branches() {
  const query = useRepoQuery<Branch[]>("branches");
  const action = useAction();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <h1>Branches</h1>
          <p>Give each idea room to develop.</p>
        </div>
      </div>
      <form
        className="inline-form"
        onSubmit={(e) => {
          e.preventDefault();
          action.mutate(
            { endpoint: "branches", body: { name } },
            { onSuccess: () => setName("") },
          );
        }}
      >
        <label htmlFor="branch-name">New branch</label>
        <input
          id="branch-name"
          placeholder="feature/your-idea"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <button className="primary" disabled={action.isPending || !name.trim()}>
          Create branch
        </button>
      </form>
      <ErrorMessage error={query.error ?? action.error} />
      {query.isPending && <Loading />}
      <div className="branch-list">
        {query.data?.map((branch) => (
          <div className="branch-row" key={branch.name}>
            <GitBranch size={20} />
            <div>
              <strong>{branch.name}</strong>
              <code>{branch.id?.slice(0, 8) ?? "No commits yet"}</code>
            </div>
            {branch.current ? (
              <span className="badge current">Current branch</span>
            ) : (
              <div className="button-row">
                <button
                  disabled={action.isPending}
                  onClick={() =>
                    action.mutate({
                      endpoint: "checkout",
                      body: { name: branch.name },
                    })
                  }
                >
                  Checkout
                </button>
                <button
                  disabled={action.isPending}
                  onClick={() =>
                    action.mutate(
                      { endpoint: "merge", body: { name: branch.name } },
                      { onSuccess: () => navigate("/changes") },
                    )
                  }
                >
                  <GitMerge size={15} />
                  Merge into current
                </button>
                <button
                  className="icon-button"
                  aria-label={`Delete ${branch.name}`}
                  disabled={action.isPending}
                  onClick={() => {
                    if (confirm(`Delete merged branch ${branch.name}?`))
                      action.mutate({
                        endpoint: `branches?name=${encodeURIComponent(branch.name)}`,
                        method: "DELETE",
                      });
                  }}
                >
                  <Trash2 size={15} />
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
