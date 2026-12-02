import {
  ArrowUpRight,
  GitBranch,
  GitCommitHorizontal,
  Files,
  CircleCheck,
} from "lucide-react";
import { Link } from "react-router-dom";
import { useRepoQuery } from "../hooks/useRepository";
import {
  Empty,
  ErrorMessage,
  Loading,
  relativeTime,
} from "../components/Common";
import type { Graph, Branch, Status } from "../types";

export function Overview() {
  const graph = useRepoQuery<Graph>("graph");
  const branches = useRepoQuery<Branch[]>("branches");
  const status = useRepoQuery<Status>("status");
  if (graph.isPending || status.isPending) return <Loading />;
  if (graph.error || status.error || branches.error)
    return (
      <ErrorMessage error={graph.error ?? status.error ?? branches.error} />
    );
  const changes = new Set(
    [...status.data!.staged, ...status.data!.unstaged]
      .map((c) => c.path)
      .concat(status.data!.untracked),
  ).size;
  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <h1>Your work, versioned.</h1>
          <p>A local view of your repository and its history.</p>
        </div>
        <Link className="button primary" to="/graph">
          Explore graph <ArrowUpRight size={16} />
        </Link>
      </div>
      <div className="stats">
        <div>
          <GitCommitHorizontal />
          <strong>{graph.data!.nodes.length}</strong>
          <span>Commits</span>
        </div>
        <div>
          <GitBranch />
          <strong>{branches.data?.length ?? 0}</strong>
          <span>Branches</span>
        </div>
        <div>
          <Files />
          <strong>{changes}</strong>
          <span>Changed files</span>
        </div>
        <div>
          <CircleCheck />
          <strong className="status-value">
            {status.data!.merging
              ? "Merging"
              : changes
                ? "In progress"
                : "Clean"}
          </strong>
          <span>Working tree</span>
        </div>
      </div>
      <div className="section-heading">
        <h2>Recent activity</h2>
        <Link to="/graph">
          View history <ArrowUpRight size={14} />
        </Link>
      </div>
      {!graph.data!.nodes.length ? (
        <Empty title="Every history starts somewhere">
          Stage your first files in Changes, then create a commit.
        </Empty>
      ) : (
        <div className="activity">
          {graph.data!.nodes.slice(0, 8).map((commit) => (
            <Link to={`/graph?commit=${commit.id}`} key={commit.id}>
              <GitCommitHorizontal size={19} />
              <div>
                <strong>{commit.message}</strong>
                <span>
                  {commit.author} · {relativeTime(commit.timestamp)}
                </span>
              </div>
              <div className="activity-refs">
                {commit.branches.map((b) => (
                  <span className="badge" key={b}>
                    {b}
                  </span>
                ))}
              </div>
              <code>{commit.id.slice(0, 8)}</code>
              <ArrowUpRight size={15} />
            </Link>
          ))}
        </div>
      )}
      <div className="local-note">
        <span className="status-dot" />
        <div>
          <strong>Local by design</strong>
          <p>
            Your files and history stay on this computer. The CLI and dashboard
            share the same engine.
          </p>
        </div>
        <code>gitmini status</code>
      </div>
    </div>
  );
}
