class GraphOperations:
    def graph(self, branch: str | None = None) -> dict:
        state = self.state()
        starts = [self.resolve(branch)] if branch else list(filter(None, [*state["branches"].values(), self.head(state)]))
        commits = self.history(starts)
        nodes = [{**commit, "short_id": commit["id"][:8],
                  "branches": [name for name, oid in state["branches"].items() if oid == commit["id"]],
                  "is_head": commit["id"] == self.head(state), "is_merge": len(commit["parents"]) > 1}
                 for commit in commits]
        return {"nodes": nodes, "edges": [{"source": c["id"], "target": parent} for c in commits for parent in c["parents"]]}
