import { memo } from "react";
import { Handle, Position, type Node, type NodeProps } from "@xyflow/react";
import { GitMerge } from "lucide-react";
import type { CommitNodeData } from "../services/graphLayout";
import { relativeTime } from "./Common";

export const CommitNode = memo(function CommitNode({
  data,
  selected,
}: NodeProps<Node<CommitNodeData>>) {
  return (
    <div
      className={`commit-node ${data.is_head ? "head-node" : ""} ${data.is_merge ? "merge-node" : ""} ${selected ? "selected" : ""}`}
      style={{ borderLeftColor: data.color }}
    >
      <Handle type="target" position={Position.Top} />
      <div className="node-top">
        <code style={{ color: data.color }}>{data.short_id}</code>
        <div>
          {data.is_merge && <GitMerge size={14} />}{" "}
          {data.is_head && <span className="head-label">HEAD</span>}
        </div>
      </div>
      <strong title={data.message}>{data.message}</strong>
      <div className="node-meta">
        <span>{data.author}</span>
        <span>{relativeTime(data.timestamp)}</span>
      </div>
      <div className="node-branches">
        {data.branches.map((branch) => (
          <span className="badge" key={branch}>
            {branch}
          </span>
        ))}
      </div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
});
