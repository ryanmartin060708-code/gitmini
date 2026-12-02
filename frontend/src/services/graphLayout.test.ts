import { describe, expect, it } from "vitest";
import { layoutGraph } from "./graphLayout";
import type { Commit } from "../types";

function node(
  id: string,
  parents: string[] = [],
  timestamp = "2026-01-01T00:00:00Z",
): Commit {
  return {
    id,
    short_id: id,
    parents,
    timestamp,
    message: id,
    author: "test",
    branches: [],
    is_head: false,
    is_merge: parents.length > 1,
  };
}

describe("commit DAG layout", () => {
  it("positions every child above its parents despite input order or clock skew", () => {
    const graph = layoutGraph({
      nodes: [
        node("base"),
        node("left", ["base"]),
        node("right", ["base"]),
        node("merge", ["left", "right"], "2020-01-01"),
      ],
      edges: [],
    });
    const map = new Map(graph.nodes.map((n) => [n.id, n]));
    for (const edge of graph.edges)
      expect(map.get(edge.source)!.position.y).toBeLessThan(
        map.get(edge.target)!.position.y,
      );
    expect(graph.edges.filter((e) => e.source === "merge")).toHaveLength(2);
    expect(map.get("left")!.position.x).not.toBe(map.get("right")!.position.x);
    expect(
      new Set(graph.nodes.map((n) => `${n.position.x},${n.position.y}`)).size,
    ).toBe(4);
  });
  it("handles 600 commits, disconnected roots and missing references", () => {
    const nodes = Array.from({ length: 600 }, (_, i) =>
      node(String(i), i ? [String(i - 1)] : []),
    );
    nodes.push(node("disconnected", ["missing"]));
    const result = layoutGraph({ nodes, edges: [] });
    expect(result.nodes).toHaveLength(601);
    expect(result.edges).toHaveLength(599);
    expect(result.missing).toBe(1);
    expect(
      new Set(result.nodes.map((n) => `${n.position.x},${n.position.y}`)).size,
    ).toBe(601);
  });
});
