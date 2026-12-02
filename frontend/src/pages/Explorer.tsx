import { useState } from "react";
import { FileText, Folder } from "lucide-react";
import { useRepoQuery } from "../hooks/useRepository";
import { Empty, ErrorMessage, Loading } from "../components/Common";

function FileTree({
  paths,
  prefix = "",
  select,
}: {
  paths: string[];
  prefix?: string;
  select: (path: string) => void;
}) {
  const names = [
    ...new Set(paths.map((path) => path.slice(prefix.length).split("/")[0])),
  ].sort();
  return (
    <div className="file-tree">
      {names.map((name) => {
        const full = prefix + name;
        const children = paths.filter((p) => p.startsWith(full + "/"));
        return children.length ? (
          <details open key={full}>
            <summary>
              <Folder size={15} />
              {name}
            </summary>
            <FileTree paths={children} prefix={full + "/"} select={select} />
          </details>
        ) : (
          <button key={full} onClick={() => select(full)}>
            <FileText size={15} />
            {name}
          </button>
        );
      })}
    </div>
  );
}

export function Explorer() {
  const files = useRepoQuery<string[]>("files");
  const [path, setPath] = useState("");
  const content = useRepoQuery<{
    content: string | null;
    binary: boolean;
    too_large: boolean;
  }>(`file?path=${encodeURIComponent(path)}`, !!path);
  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <h1>Repository explorer</h1>
          <p>Inspect the files in your staging index and working tree.</p>
        </div>
      </div>
      <ErrorMessage error={files.error} />
      {files.isPending ? (
        <Loading />
      ) : (
        <div className="explorer-layout">
          <aside>
            <FileTree paths={files.data ?? []} select={setPath} />
          </aside>
          <div>
            {path ? (
              <>
                <div className="patch-title">{path}</div>
                <ErrorMessage error={content.error} />
                {content.isPending ? (
                  <Loading />
                ) : (
                  <pre className="source-view">
                    {content.data?.binary
                      ? "Binary file — preview unavailable."
                      : content.data?.too_large
                        ? "File is larger than the 1 MB preview limit."
                        : content.data?.content}
                  </pre>
                )}
              </>
            ) : (
              <Empty title="Take a closer look">
                Select a tracked file from the tree.
              </Empty>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
