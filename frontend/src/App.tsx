import { lazy, Suspense, useState } from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import {
  GitBranch,
  GitGraph,
  LayoutDashboard,
  Files,
  FolderTree,
  Settings as SettingsIcon,
  Terminal,
  ChevronDown,
  RefreshCw,
} from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import { RepoContext, useAction, useRepoQuery } from "./hooks/useRepository";
import type { Repository, Status } from "./types";
import { Overview } from "./pages/Overview";
import { Changes } from "./pages/Changes";
import { Branches } from "./pages/Branches";
import { Explorer } from "./pages/Explorer";
import { Settings } from "./pages/Settings";
import { Empty, ErrorMessage, Loading } from "./components/Common";

const navigation = [
  ["/", "Overview", LayoutDashboard],
  ["/graph", "Commit Graph", GitGraph],
  ["/changes", "Changes", Files],
  ["/explorer", "Repository Explorer", FolderTree],
  ["/branches", "Branches", GitBranch],
  ["/settings", "Settings", SettingsIcon],
] as const;
const CommitGraph = lazy(() =>
  import("./pages/CommitGraph").then((module) => ({
    default: module.CommitGraph,
  })),
);

function Shell({
  repo,
  setRepo,
}: {
  repo: string;
  setRepo: (id: string) => void;
}) {
  const repos = useRepoQuery<Repository[]>("repositories");
  const current = repos.data?.find((r) => r.id === repo);
  const status = useRepoQuery<Status>("status", !!current?.initialized);
  const action = useAction();
  const cache = useQueryClient();
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <NavLink to="/" className="brand">
          <span className="brand-symbol">
            <GitBranch size={23} />
          </span>
          gitmini<span className="version">v0.1</span>
        </NavLink>
        <div className="workspace-label">Workspace</div>
        <nav>
          {navigation.map(([path, label, Icon]) => (
            <NavLink end={path === "/"} to={path} key={path}>
              <Icon size={18} />
              <span>{label}</span>
              {path === "/changes" && !!status.data?.staged.length && (
                <b>{status.data.staged.length}</b>
              )}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <Terminal size={17} />
          <span>Built for local work</span>
          <span className="status-dot" />
        </div>
      </aside>
      <div className="main-shell">
        <header className="toolbar">
          <div className="repo-picker">
            <FolderTree size={18} />
            <select
              aria-label="Repository"
              value={repo}
              onChange={(e) => setRepo(e.target.value)}
            >
              {repos.data?.map((r) => (
                <option value={r.id} key={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
            <ChevronDown size={12} />
          </div>
          <span className="toolbar-divider" />
          <span className="toolbar-branch">
            <GitBranch size={15} />
            {status.data?.branch ??
              (status.data?.head ? "Detached HEAD" : "No branch")}
          </span>
          <div className="toolbar-right">
            <span className="connection">
              <span className="status-dot" />
              {repos.error ? "Disconnected" : "Local repository"}
            </span>
            <button
              className="icon-button"
              aria-label="Refresh repository"
              onClick={() => void cache.invalidateQueries()}
            >
              <RefreshCw size={16} />
            </button>
          </div>
        </header>
        <main>
          {repos.isPending ? (
            <Loading />
          ) : repos.error ? (
            <>
              <ErrorMessage error={repos.error} />
              <Empty title="Connect your local engine">
                Start the backend with gitmini serve, then refresh.
              </Empty>
            </>
          ) : !current ? (
            <Empty title="No allowed repository">
              Start gitmini serve with a repository path.
            </Empty>
          ) : !current.initialized ? (
            <div className="onboarding">
              <Empty title="Make room for your history">
                Initialize gitmini in {current.path}. Your existing files stay
                in place.
              </Empty>
              <button
                className="primary"
                disabled={action.isPending}
                onClick={() => action.mutate({ endpoint: "init", body: {} })}
              >
                Initialize repository
              </button>
              <ErrorMessage error={action.error} />
            </div>
          ) : (
            <Routes>
              <Route path="/" element={<Overview />} />
              <Route
                path="/graph"
                element={
                  <Suspense fallback={<Loading />}>
                    <CommitGraph />
                  </Suspense>
                }
              />
              <Route path="/changes" element={<Changes />} />
              <Route path="/explorer" element={<Explorer />} />
              <Route path="/branches" element={<Branches />} />
              <Route path="/settings" element={<Settings />} />
              <Route
                path="*"
                element={
                  <Empty title="Page not found">
                    Choose a page in the sidebar.
                  </Empty>
                }
              />
            </Routes>
          )}
        </main>
      </div>
    </div>
  );
}

export default function App() {
  const [repo, setRepo] = useState("0");
  return (
    <RepoContext.Provider value={repo}>
      <Shell key={repo} repo={repo} setRepo={setRepo} />
    </RepoContext.Provider>
  );
}
