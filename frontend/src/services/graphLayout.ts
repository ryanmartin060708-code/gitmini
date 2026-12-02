import type { Edge, Node } from "@xyflow/react";
import type { Commit, Graph } from "../types";

export type CommitNodeData = Commit & { lane: number; color: string };
export const laneColors = [
  "#9bc7a7",
  "#b4a4d4",
  "#81b6c9",
  "#d4b685",
  "#cb9397",
  "#9faed0",
];

/** Child-first Kahn ordering, longest-path generations, and inherited branch lanes. */
export function layoutGraph(graph: Graph): {
  nodes: Node<CommitNodeData>[];
  edges: Edge[];
  missing: number;
} {
  const byId = new Map(graph.nodes.map((node) => [node.id, node]));
  const children = new Map(
    graph.nodes.map((node) => [node.id, [] as string[]]),
  );
  let missing = 0;
  for (const node of graph.nodes)
    for (const parent of node.parents) {
      if (byId.has(parent)) children.get(parent)!.push(node.id);
      else missing++;
    }
  const remaining = new Map([...children].map(([id, ids]) => [id, ids.length]));
  const ready = graph.nodes.filter((node) => !remaining.get(node.id));
  const order: Commit[] = [];
  while (ready.length) {
    ready.sort(
      (a, b) =>
        b.timestamp.localeCompare(a.timestamp) || a.id.localeCompare(b.id),
    );
    const node = ready.shift()!;
    order.push(node);
    for (const parent of node.parents)
      if (remaining.has(parent)) {
        remaining.set(parent, remaining.get(parent)! - 1);
        if (remaining.get(parent) === 0) ready.push(byId.get(parent)!);
      }
  }
  // Malformed cyclic input remains inspectable without an infinite layout loop.
  for (const node of graph.nodes)
    if (!order.some((n) => n.id === node.id)) order.push(node);
  const generations = new Map<string, number>();
  const lanes = new Map<string, number>();
  const occupied = new Map<number, Set<number>>();
  const preferred = new Map<string, number>();
  let nextLane = 0;
  const nodes = order.map((commit) => {
    const generation = Math.max(
      0,
      ...children.get(commit.id)!.map((id) => (generations.get(id) ?? -1) + 1),
    );
    const row = occupied.get(generation) ?? new Set<number>();
    let lane = preferred.get(commit.id) ?? nextLane++;
    while (row.has(lane)) lane++;
    nextLane = Math.max(nextLane, lane + 1);
    row.add(lane);
    occupied.set(generation, row);
    generations.set(commit.id, generation);
    lanes.set(commit.id, lane);
    commit.parents.forEach((parent, index) => {
      if (!preferred.has(parent))
        preferred.set(parent, index === 0 ? lane : nextLane++);
    });
    return {
      id: commit.id,
      type: "commit",
      position: { x: lane * 340, y: generation * 190 },
      data: { ...commit, lane, color: laneColors[lane % laneColors.length] },
    };
  });
  const edges: Edge[] = [];
  for (const node of order)
    node.parents.forEach((parent, index) => {
      if (!byId.has(parent)) return;
      edges.push({
        id: `${node.id}-${parent}`,
        source: node.id,
        target: parent,
        type: "smoothstep",
        style: {
          stroke:
            laneColors[
              (lanes.get(index === 0 ? node.id : parent) ?? 0) %
                laneColors.length
            ],
          strokeWidth: 2,
          opacity: 0.7,
        },
        zIndex: -1,
      });
    });
  return { nodes, edges, missing };
}
