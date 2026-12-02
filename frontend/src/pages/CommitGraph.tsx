import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
} from "@xyflow/react";
import { Focus, GitBranch } from "lucide-react";
import { useRepoQuery } from "../hooks/useRepository";
import { layoutGraph, laneColors } from "../services/graphLayout";
import { CommitNode } from "../components/CommitNode";
import { CommitDetails } from "../components/CommitDetails";
import { Empty, ErrorMessage, Loading } from "../components/Common";
import type { Branch, Graph } from "../types";

const nodeTypes = { commit: CommitNode };

function GraphCanvas() {
  const [branch, setBranch] = useState("");
  const [search, setSearch] = useSearchParams();
  const selected = search.get("commit");
  const graph = useRepoQuery<Graph>(
    `graph${branch ? `?branch=${encodeURIComponent(branch)}` : ""}`,
  );
  const branches = useRepoQuery<Branch[]>("branches");
  const layout = useMemo(
    () => layoutGraph(graph.data ?? { nodes: [], edges: [] }),
    [graph.data],
  );
  const flow = useReactFlow();
  const select = (id: string) => {
    setSearch({ commit: id });
    void flow.fitView({
      nodes: [{ id }],
      maxZoom: 1,
      duration: 300,
      padding: 0.5,
    });
  };
  return (
    <div className="graph-page">
      <div className="graph-header">
        <div>
          <h1>Commit graph</h1>
          <p>{graph.data?.nodes.length ?? 0} commits · a map of your work</p>
        </div>
        <div className="button-row">
          <label className="branch-filter">
            <GitBranch size={15} />
            <select
              aria-label="Filter graph by branch"
              value={branch}
              onChange={(e) => setBranch(e.target.value)}
            >
              <option value="">All branches</option>
              {branches.data?.map((b) => (
                <option key={b.name}>{b.name}</option>
              ))}
            </select>
          </label>
          <button
            onClick={() => {
              const head = layout.nodes.find((n) => n.data.is_head);
              if (head) select(head.id);
            }}
          >
            <Focus size={15} />
            Find HEAD
          </button>
        </div>
      </div>
      <ErrorMessage error={graph.error ?? branches.error} />
      {graph.isPending ? (
        <Loading />
      ) : !layout.nodes.length ? (
        <Empty title="Your story starts with a commit">
          Stage and commit files to see your history take shape.
        </Empty>
      ) : (
        <div className="graph-body">
          <div className="flow-container">
            <ReactFlow
              nodes={layout.nodes.map((n) => ({
                ...n,
                selected: n.id === selected,
              }))}
              edges={layout.edges}
              nodeTypes={nodeTypes}
              onNodeClick={(_, node) => select(node.id)}
              onNodeDoubleClick={(_, node) => select(node.id)}
              nodesDraggable={false}
              nodesConnectable={false}
              fitView
              fitViewOptions={{
                nodes: layout.nodes.slice(0, 10),
                maxZoom: 1,
                padding: 0.2,
              }}
              minZoom={0.03}
              maxZoom={1.5}
              colorMode="dark"
              onlyRenderVisibleElements
            >
              <Background gap={24} size={1} color="#303535" />
              <Controls showInteractive={false} />
              <MiniMap
                pannable
                zoomable
                nodeColor={(n) => String(n.data.color ?? "#9bc7a7")}
              />
            </ReactFlow>
            <div className="graph-legend">
              <span>
                <i style={{ background: laneColors[0] }} />
                First-parent lane
              </span>
              <span>
                <i style={{ background: laneColors[1] }} />
                Diverging lane
              </span>
              <span className="head-label">HEAD</span>
              <span>Current commit</span>
              <span>⑂ Merge</span>
              {layout.missing > 0 && (
                <span>{layout.missing} missing parent references</span>
              )}
            </div>
          </div>
          {selected && (
            <CommitDetails
              id={selected}
              select={select}
              close={() => setSearch({})}
            />
          )}
        </div>
      )}
    </div>
  );
}

export function CommitGraph() {
  return (
    <ReactFlowProvider>
      <GraphCanvas />
    </ReactFlowProvider>
  );
}
