import { useRepoQuery } from "../hooks/useRepository";
import { ErrorMessage, Loading } from "../components/Common";

export function Settings() {
  const query = useRepoQuery<{
    path: string;
    config: { version: number; default_branch: string };
  }>("info");
  return (
    <div className="page narrow">
      <div className="page-heading">
        <div>
          <h1>Repository settings</h1>
          <p>Local storage and connection details.</p>
        </div>
      </div>
      {query.isPending ? (
        <Loading />
      ) : (
        <>
          <ErrorMessage error={query.error} />
          <dl className="settings-list">
            <dt>Repository location</dt>
            <dd>
              <code>{query.data?.path}</code>
            </dd>
            <dt>Object storage</dt>
            <dd>SHA-256 · immutable blobs, trees, and commits</dd>
            <dt>Default branch</dt>
            <dd>{query.data?.config.default_branch}</dd>
            <dt>Format version</dt>
            <dd>{query.data?.config.version}</dd>
            <dt>Connection</dt>
            <dd>Localhost · API and CLI share disk state</dd>
          </dl>
        </>
      )}
      <section className="settings-note">
        <h2>Open another repository</h2>
        <p>
          Stop the backend and restart it with an explicit allowlist. Every
          allowed repository appears in the toolbar.
        </p>
        <pre>gitmini serve --repo /path/to/one --repo /path/to/two</pre>
        <p>
          The dashboard cannot browse arbitrary directories on your computer.
        </p>
      </section>
    </div>
  );
}
