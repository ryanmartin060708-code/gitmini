import { AlertCircle, GitCommitHorizontal, LoaderCircle } from "lucide-react";
import type { ReactNode } from "react";
import type { Patch } from "../types";

export function Empty({
  title,
  children,
}: {
  title: string;
  children?: ReactNode;
}) {
  return (
    <div className="empty">
      <GitCommitHorizontal size={32} />
      <h2>{title}</h2>
      <p>{children}</p>
    </div>
  );
}
export function Loading() {
  return (
    <div className="loading" role="status">
      <LoaderCircle className="spin" size={18} /> Loading repository…
    </div>
  );
}
export function ErrorMessage({ error }: { error: Error | null }) {
  return error ? (
    <div className="error" role="alert">
      <AlertCircle size={16} />
      {error.message}
    </div>
  ) : null;
}
export function PatchViewer({ patch }: { patch: Patch }) {
  return (
    <div className="patch">
      <div className="patch-title">
        <span>{patch.path}</span>
        <span>
          <b className="added">+{patch.additions}</b>{" "}
          <b className="deleted">−{patch.deletions}</b>
        </span>
      </div>
      <pre>
        {patch.patch.split("\n").map((line, i) => (
          <div
            key={i}
            className={
              line.startsWith("+") && !line.startsWith("+++")
                ? "line-add"
                : line.startsWith("-") && !line.startsWith("---")
                  ? "line-delete"
                  : line.startsWith("@@")
                    ? "line-hunk"
                    : ""
            }
          >
            {line || " "}
          </div>
        ))}
      </pre>
    </div>
  );
}
export function relativeTime(timestamp: string) {
  const seconds = Math.round((Date.parse(timestamp) - Date.now()) / 1000);
  const fmt = new Intl.RelativeTimeFormat("en", { numeric: "auto" });
  if (Math.abs(seconds) < 60) return fmt.format(seconds, "second");
  if (Math.abs(seconds) < 3600)
    return fmt.format(Math.round(seconds / 60), "minute");
  if (Math.abs(seconds) < 86400)
    return fmt.format(Math.round(seconds / 3600), "hour");
  return fmt.format(Math.round(seconds / 86400), "day");
}
