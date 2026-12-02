export type Change = { path: string; status: "added" | "modified" | "deleted" };
export type Patch = Change & {
  binary: boolean;
  additions: number;
  deletions: number;
  patch: string;
};
export type Status = {
  branch: string | null;
  head: string | null;
  staged: Change[];
  unstaged: Change[];
  untracked: string[];
  conflicts: string[];
  merging: boolean;
  merge_source: string | null;
};
export type Branch = { name: string; id: string | null; current: boolean };
export type Commit = {
  id: string;
  short_id: string;
  message: string;
  author: string;
  timestamp: string;
  parents: string[];
  branches: string[];
  is_head: boolean;
  is_merge: boolean;
};
export type Graph = {
  nodes: Commit[];
  edges: { source: string; target: string }[];
};
export type Detail = Commit & { changes: Patch[] };
export type Repository = {
  id: string;
  name: string;
  path: string;
  initialized: boolean;
};
export type BlobView = {
  content: string | null;
  binary: boolean;
  exists: boolean;
};
export type Conflict = {
  path: string;
  base: BlobView;
  ours: BlobView;
  theirs: BlobView;
};
